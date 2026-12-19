import codecs
import csv
import io
import re
import smtplib
import time
import zipfile
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest import mock
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.html import escape
from django.utils.http import urlsafe_base64_encode

from accounts.models import Account, Currency
from categories.models import Category, CategoryType
from profiles.models import Profile
from reviews.models import Review, ReviewStatus
from transactions.models import Transaction, TransactionType
from transfers.models import Transfer
from users.emails import (
    mask_email,
    send_password_changed_email,
    send_verification_email,
    send_welcome_email,
)
from users.forms import LoginForm, SignUpForm
from users.tokens import (
    EMAIL_VERIFICATION_TIMEOUT,
    EmailVerificationTokenGenerator,
    email_verification_token,
)

User = get_user_model()

PASSWORD = 'Sup3r-Segura-2026!'
DUPLICATE_EMAIL_MESSAGE = 'Já existe um usuário com este e-mail.'
INVALID_LOGIN_MESSAGE = (
    'E-mail ou senha inválidos. Verifique os dados e tente novamente.'
)
REQUIRED_MESSAGE = 'Este campo é obrigatório.'


def create_user(email='maria@example.com', password=PASSWORD, **extra):
    extra.setdefault('first_name', 'Maria')
    extra.setdefault('last_name', 'Silva')
    # Terms accepted, or TermsAcceptanceMiddleware redirects (18.5.5).
    extra.setdefault('terms_version', settings.TERMS_VERSION)
    return User.objects.create_user(email=email, password=password, **extra)


def signup_data(**overrides):
    data = {
        'first_name': 'João',
        'last_name': 'Souza',
        'email': 'joao@example.com',
        'password1': PASSWORD,
        'password2': PASSWORD,
        'accept_terms': 'on',
    }
    data.update(overrides)
    return data


class UserManagerCreateUserTests(TestCase):
    """PRD 9.1.1 and 9.1.2: UserManager.create_user."""

    def test_create_user_lowercases_email_domain(self):
        user = create_user(email='maria@EXAMPLE.COM')
        self.assertEqual(user.email, 'maria@example.com')

    def test_create_user_lowercases_email_local_part(self):
        # The manager calls normalize_email() and then .lower() on the
        # whole address, so the local part is lowercased as well.
        user = create_user(email='Maria.Silva@Example.com')
        self.assertEqual(user.email, 'maria.silva@example.com')

    def test_create_user_hashes_password(self):
        user = create_user()
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.check_password('senha-errada'))

    def test_create_user_without_password_has_unusable_password(self):
        user = create_user(password=None)
        self.assertFalse(user.has_usable_password())

    def test_create_user_is_not_staff_nor_superuser(self):
        user = create_user()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_create_user_has_no_username(self):
        user = create_user()
        self.assertIsNone(getattr(user, 'username', None))
        self.assertEqual(User.USERNAME_FIELD, 'email')
        self.assertEqual(user.get_username(), 'maria@example.com')

    def test_create_user_persists_names(self):
        user = create_user()
        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Maria')
        self.assertEqual(user.last_name, 'Silva')

    def test_str_returns_email(self):
        user = create_user()
        self.assertEqual(str(user), 'maria@example.com')

    def test_create_user_with_none_email_raises_value_error(self):
        with self.assertRaisesMessage(ValueError, 'O e-mail é obrigatório.'):
            User.objects.create_user(email=None, password=PASSWORD)
        self.assertFalse(User.objects.exists())

    def test_create_user_with_empty_email_raises_value_error(self):
        with self.assertRaisesMessage(ValueError, 'O e-mail é obrigatório.'):
            User.objects.create_user(email='', password=PASSWORD)
        self.assertFalse(User.objects.exists())


class UserManagerCreateSuperuserTests(TestCase):
    """PRD 9.1.3: UserManager.create_superuser."""

    def test_create_superuser_sets_staff_and_superuser_flags(self):
        admin = User.objects.create_superuser(
            email='Admin@Example.com', password=PASSWORD,
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)
        self.assertEqual(admin.email, 'admin@example.com')
        self.assertTrue(admin.check_password(PASSWORD))

    def test_create_superuser_with_is_staff_false_raises_value_error(self):
        with self.assertRaisesMessage(
            ValueError, 'O superusuário precisa ter is_staff=True.',
        ):
            User.objects.create_superuser(
                email='admin@example.com', password=PASSWORD, is_staff=False,
            )
        self.assertFalse(User.objects.exists())

    def test_create_superuser_with_is_superuser_false_raises_value_error(
        self,
    ):
        with self.assertRaisesMessage(
            ValueError, 'O superusuário precisa ter is_superuser=True.',
        ):
            User.objects.create_superuser(
                email='admin@example.com',
                password=PASSWORD,
                is_superuser=False,
            )
        self.assertFalse(User.objects.exists())


class SignUpViewTests(TestCase):
    """PRD 9.1.4 and 9.1.5: sign up view."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('signup')
        cls.existing_user = create_user()

    def test_get_renders_signup_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/signup.html')
        self.assertIsInstance(response.context['form'], SignUpForm)

    def test_valid_signup_creates_user(self):
        self.client.post(self.url, signup_data())
        user = User.objects.get(email='joao@example.com')
        self.assertEqual(user.first_name, 'João')
        self.assertEqual(user.last_name, 'Souza')
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_staff)

    def test_valid_signup_redirects_to_dashboard(self):
        response = self.client.post(self.url, signup_data())
        self.assertRedirects(response, reverse('dashboard'))

    def test_valid_signup_logs_user_in(self):
        response = self.client.post(self.url, signup_data(), follow=True)
        user = User.objects.get(email='joao@example.com')
        self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(response.wsgi_request.user, user)

    def test_valid_signup_normalizes_email_to_lowercase(self):
        self.client.post(
            self.url, signup_data(email='  Joao.Souza@Example.COM  '),
        )
        self.assertTrue(
            User.objects.filter(email='joao.souza@example.com').exists(),
        )

    def test_authenticated_user_is_redirected_to_dashboard(self):
        self.client.force_login(self.existing_user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('dashboard'))

    def test_authenticated_user_post_does_not_create_user(self):
        self.client.force_login(self.existing_user)
        response = self.client.post(self.url, signup_data())
        self.assertRedirects(response, reverse('dashboard'))
        self.assertFalse(User.objects.filter(email='joao@example.com').exists())

    def test_first_name_is_required(self):
        response = self.client.post(self.url, signup_data(first_name=''))
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'first_name', REQUIRED_MESSAGE,
        )
        self.assertFalse(User.objects.filter(email='joao@example.com').exists())

    def test_last_name_is_required(self):
        response = self.client.post(self.url, signup_data(last_name=''))
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'last_name', REQUIRED_MESSAGE,
        )
        self.assertFalse(User.objects.filter(email='joao@example.com').exists())

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(
            self.url, signup_data(password2='Outra-Senha-2026!'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['form'].errors)
        self.assertFalse(User.objects.filter(email='joao@example.com').exists())
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_duplicate_email_is_rejected(self):
        response = self.client.post(
            self.url, signup_data(email='maria@example.com'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'email', DUPLICATE_EMAIL_MESSAGE,
        )
        self.assertContains(response, DUPLICATE_EMAIL_MESSAGE)
        self.assertEqual(User.objects.count(), 1)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_duplicate_email_with_different_case_is_rejected(self):
        response = self.client.post(
            self.url, signup_data(email='MARIA@Example.COM'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'email', DUPLICATE_EMAIL_MESSAGE,
        )
        self.assertEqual(User.objects.count(), 1)
        self.assertNotIn(SESSION_KEY, self.client.session)


class LoginViewTests(TestCase):
    """PRD 9.1.6: login by e-mail."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('login')
        cls.user = create_user()

    def test_get_renders_login_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/login.html')
        self.assertIsInstance(response.context['form'], LoginForm)

    def test_login_with_email_redirects_to_dashboard(self):
        response = self.client.post(
            self.url, {'username': 'maria@example.com', 'password': PASSWORD},
        )
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(int(self.client.session[SESSION_KEY]), self.user.pk)

    def test_login_email_is_case_insensitive(self):
        response = self.client.post(
            self.url,
            {'username': '  MARIA@Example.COM ', 'password': PASSWORD},
        )
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(int(self.client.session[SESSION_KEY]), self.user.pk)

    def test_login_with_wrong_password_shows_error(self):
        response = self.client.post(
            self.url,
            {'username': 'maria@example.com', 'password': 'senha-errada'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], None, INVALID_LOGIN_MESSAGE,
        )
        self.assertContains(response, INVALID_LOGIN_MESSAGE)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_with_unknown_email_shows_error(self):
        response = self.client.post(
            self.url,
            {'username': 'ninguem@example.com', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], None, INVALID_LOGIN_MESSAGE,
        )
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_with_inactive_user_fails(self):
        create_user(email='inativo@example.com', is_active=False)
        response = self.client.post(
            self.url,
            {'username': 'inativo@example.com', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_authenticated_user_is_redirected_to_dashboard(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('dashboard'))


class LogoutViewTests(TestCase):
    """PRD 9.1.7: logout via POST."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('logout')
        cls.user = create_user()

    def setUp(self):
        self.client.force_login(self.user)

    def test_logout_post_redirects_to_home(self):
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse('home'))

    def test_logout_post_ends_session(self):
        self.client.post(self.url)
        self.assertNotIn(SESSION_KEY, self.client.session)
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(
            response, f'{reverse("login")}?next={reverse("dashboard")}',
        )

    def test_logout_get_is_not_allowed(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(int(self.client.session[SESSION_KEY]), self.user.pk)


class UserAdminEmailNormalizationTests(TestCase):
    """Users saved through the admin keep the lowercase e-mail rule."""

    @classmethod
    def setUpTestData(cls):
        cls.admin_user = User.objects.create_superuser(
            email='admin@example.com',
            password=PASSWORD,
            first_name='Ana',
            last_name='Admin',
            terms_version=settings.TERMS_VERSION,
        )
        cls.user = create_user()

    def setUp(self):
        self.client.force_login(self.admin_user)

    def test_admin_add_form_lowercases_email(self):
        response = self.client.post(
            reverse('admin:users_user_add'),
            {
                'email': '  Joao.Souza@EXAMPLE.com ',
                'first_name': 'João',
                'last_name': 'Souza',
                'usable_password': 'true',
                'password1': PASSWORD,
                'password2': PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            User.objects.filter(email='joao.souza@example.com').exists(),
        )

    def test_user_created_in_admin_can_log_in_with_lowercase_email(self):
        self.client.post(
            reverse('admin:users_user_add'),
            {
                'email': 'Joao@Example.COM',
                'first_name': 'João',
                'last_name': 'Souza',
                'usable_password': 'true',
                'password1': PASSWORD,
                'password2': PASSWORD,
            },
        )
        self.client.logout()
        response = self.client.post(
            reverse('login'),
            {'username': 'joao@example.com', 'password': PASSWORD},
        )
        # A user created in the admin still has to accept the terms (RF84).
        self.assertRedirects(
            response, reverse('dashboard'), fetch_redirect_response=False,
        )

    def test_admin_change_form_lowercases_email(self):
        response = self.client.post(
            reverse('admin:users_user_change', args=[self.user.pk]),
            {
                'email': 'Maria.Nova@EXAMPLE.com',
                'first_name': 'Maria',
                'last_name': 'Silva',
                'is_active': 'on',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria.nova@example.com')

    def test_admin_change_form_rejects_duplicate_email_in_other_case(self):
        response = self.client.post(
            reverse('admin:users_user_change', args=[self.user.pk]),
            {
                'email': 'ADMIN@example.com',
                'first_name': 'Maria',
                'last_name': 'Silva',
                'is_active': 'on',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['adminform'].form.is_valid())
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')


class SignUpLanguageTests(TestCase):
    """The visitor's language becomes the profile language (PRD RF40)."""

    def test_signup_saves_active_language_in_profile(self):
        cases = (
            ({}, 'pt-br'),
            ({'HTTP_ACCEPT_LANGUAGE': 'en-US,en;q=0.9'}, 'en-gb'),
        )
        for index, (headers, language) in enumerate(cases):
            with self.subTest(language=language):
                email = f'pessoa{index}@example.com'
                self.client.post(
                    reverse('signup'), signup_data(email=email), **headers,
                )
                user = User.objects.get(email=email)
                self.assertEqual(user.profile.language, language)
                self.client.logout()

    def test_signup_uses_language_cookie(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'en-gb'
        self.client.post(reverse('signup'), signup_data())
        user = User.objects.get(email='joao@example.com')
        self.assertEqual(user.profile.language, 'en-gb')


# E-mail confirmation and welcome (PRD Sprint 17, RF62-RF67).

VERIFY_LINK_RE = re.compile(r'https?://\S+/verify-email/[^/\s]+/[^/\s]+/')
SEND_PATH = 'users.emails.EmailMultiAlternatives.send'
CONFIRMED_MESSAGE = 'E-mail confirmado. Boas-vindas ao Finanpy!'
SIGNUP_FAILURE_MESSAGE = (
    "Não conseguimos enviar o e-mail de confirmação. Use 'Reenviar link'."
)


def verify_path(user, token=None):
    return reverse(
        'verify_email',
        kwargs={
            'uidb64': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': token or email_verification_token.make_token(user),
        },
    )


def link_path(message):
    """Path of the confirmation link found in an e-mail's text body."""
    match = VERIFY_LINK_RE.search(message.body)
    return urlsplit(match.group(0)).path if match else None


def set_language(user, language):
    Profile.objects.filter(user=user).update(language=language)


class SignUpVerificationEmailTests(TestCase):
    """17.7.1: sign up sends the confirmation link (RF62, RF66)."""

    def test_signup_sends_one_email_with_valid_link(self):
        response = self.client.post(reverse('signup'), signup_data())
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['joao@example.com'])
        self.assertEqual(message.from_email, settings.DEFAULT_FROM_EMAIL)
        self.assertEqual(message.subject, 'Confirme seu e-mail no Finanpy')
        self.assertIn('Olá, João!', message.body)
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, 'text/html')
        self.assertIn('Confirmar e-mail', html)

        user = User.objects.get(email='joao@example.com')
        self.assertFalse(user.email_verified)
        self.assertIsNotNone(user.verification_sent_at)
        path = link_path(message)
        self.assertIsNotNone(path)
        self.assertIn(path, html)
        self.client.logout()
        self.client.get(path)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)

    def test_signup_email_uses_active_language(self):
        self.client.post(
            reverse('signup'), signup_data(),
            HTTP_ACCEPT_LANGUAGE='en-GB,en;q=0.9',
        )
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Confirm your email on Finanpy')
        self.assertIn('Hello, João!', message.body)
        self.assertIn('lang="en-gb"', message.alternatives[0][0])

    def test_smtp_failure_does_not_prevent_signup(self):
        with (
            mock.patch(SEND_PATH, side_effect=smtplib.SMTPException('down')),
            self.assertLogs('users.emails', 'ERROR'),
        ):
            response = self.client.post(
                reverse('signup'), signup_data(), follow=True,
            )
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(email='joao@example.com')
        self.assertEqual(response.wsgi_request.user, user)
        self.assertIsNone(user.verification_sent_at)
        self.assertContains(response, escape(SIGNUP_FAILURE_MESSAGE))
        self.assertContains(response, 'data-email-verification-notice')


class EmailVerificationTokenTests(TestCase):
    """17.3.1: 3-day, single-use token."""

    def setUp(self):
        self.user = create_user()

    def test_token_is_valid_for_three_days(self):
        self.assertEqual(EMAIL_VERIFICATION_TIMEOUT, 3 * 24 * 60 * 60)
        token = email_verification_token.make_token(self.user)
        self.assertTrue(email_verification_token.check_token(self.user, token))
        cases = (
            (timedelta(days=3, seconds=-1), True),
            (timedelta(days=3, seconds=1), False),
        )
        for delta, expected in cases:
            with self.subTest(delta=delta), mock.patch.object(
                EmailVerificationTokenGenerator, '_now',
                return_value=datetime.now() + delta,
            ):
                self.assertIs(
                    email_verification_token.check_token(self.user, token),
                    expected,
                )

    def test_token_stops_working_once_email_is_verified(self):
        token = email_verification_token.make_token(self.user)
        self.user.email_verified = True
        self.assertFalse(
            email_verification_token.check_token(self.user, token),
        )

    def test_token_ignores_password_reset_timeout(self):
        token = email_verification_token.make_token(self.user)
        with self.settings(PASSWORD_RESET_TIMEOUT=60), mock.patch.object(
            EmailVerificationTokenGenerator, '_now',
            return_value=datetime.now() + timedelta(days=1),
        ):
            self.assertTrue(
                email_verification_token.check_token(self.user, token),
            )


class EmailVerifyViewTests(TestCase):
    """17.7.2: the link confirms the e-mail (RF64) and welcomes (RF65)."""

    def setUp(self):
        self.user = create_user()

    def assert_invalid(self, response, reason_text):
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'users/verify_email_invalid.html')
        self.assertContains(response, reason_text)
        self.user.refresh_from_db()
        self.assertEqual(len(mail.outbox), 0)

    def test_anonymous_link_confirms_and_goes_to_login(self):
        response = self.client.get(verify_path(self.user), follow=True)
        self.assertRedirects(response, reverse('login'))
        self.assertContains(response, CONFIRMED_MESSAGE)
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)
        self.assertIsNotNone(self.user.email_verified_at)

    def test_logged_in_link_confirms_and_goes_to_dashboard(self):
        self.client.force_login(self.user)
        response = self.client.get(verify_path(self.user), follow=True)
        self.assertRedirects(response, reverse('dashboard'))
        self.assertContains(response, CONFIRMED_MESSAGE)
        self.assertNotContains(response, 'data-email-verification-notice')

    def test_link_opened_in_another_session_confirms(self):
        self.client.force_login(self.user)
        dashboard = self.client.get(reverse('dashboard'))
        self.assertContains(dashboard, 'data-email-verification-notice')

        other_device = self.client_class()
        other_device.get(verify_path(self.user))

        dashboard = self.client.get(reverse('dashboard'))
        self.assertNotContains(dashboard, 'data-email-verification-notice')

    def test_welcome_email_is_sent_once(self):
        path = verify_path(self.user)
        self.client.get(path)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['maria@example.com'])
        self.assertEqual(message.subject, 'Boas-vindas ao Finanpy')
        self.assertIn('Boas-vindas ao Finanpy, Maria!', message.body)
        self.assertIn('Crie uma categoria', message.body)
        dashboard_url = 'http://testserver/dashboard/'
        self.assertIn(dashboard_url, message.body)
        self.assertIn(dashboard_url, message.alternatives[0][0])

        response = self.client.get(path)
        self.assertTemplateUsed(response, 'users/verify_email_invalid.html')
        self.assertEqual(len(mail.outbox), 1)

    def test_reused_link_is_refused(self):
        path = verify_path(self.user)
        self.client.get(path)
        mail.outbox.clear()
        response = self.client.get(path)
        self.assert_invalid(response, 'Este link já foi usado')

    def test_expired_link_is_refused(self):
        path = verify_path(self.user)
        with mock.patch.object(
            EmailVerificationTokenGenerator, '_now',
            return_value=datetime.now() + timedelta(days=3, seconds=1),
        ):
            response = self.client.get(path)
        self.assert_invalid(response, 'Este link expirou')
        self.assertFalse(self.user.email_verified)
        self.assertContains(response, reverse('login'))

    def test_tampered_links_are_refused(self):
        token = email_verification_token.make_token(self.user)
        tampered = token[:-1] + ('a' if token[-1] != 'a' else 'b')
        other = create_user(email='outra@example.com')
        paths = (
            verify_path(self.user, tampered),
            verify_path(self.user, 'abc'),
            verify_path(other, token),
            reverse('verify_email', kwargs={'uidb64': 'xx', 'token': token}),
            reverse(
                'verify_email',
                kwargs={
                    'uidb64': urlsafe_base64_encode(b'999999'),
                    'token': token,
                },
            ),
        )
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assert_invalid(response, 'Link inválido')
                self.assertFalse(self.user.email_verified)

    def test_link_for_old_email_is_refused(self):
        path = verify_path(self.user)
        User.objects.filter(pk=self.user.pk).update(email='nova@example.com')
        response = self.client.get(path)
        self.assert_invalid(response, 'Link inválido')

    def test_invalid_page_offers_resend_to_logged_in_user(self):
        self.client.force_login(self.user)
        response = self.client.get(verify_path(self.user, 'abc'))
        self.assertContains(response, reverse('verify_email_resend'))
        self.assertContains(response, 'Reenviar link')

    def test_post_is_not_allowed(self):
        response = self.client.post(verify_path(self.user))
        self.assertEqual(response.status_code, 405)
        self.user.refresh_from_db()
        self.assertFalse(self.user.email_verified)

    def test_welcome_failure_still_confirms(self):
        with (
            mock.patch(SEND_PATH, side_effect=OSError('down')),
            self.assertLogs('users.emails', 'ERROR'),
        ):
            response = self.client.get(verify_path(self.user))
        self.assertRedirects(response, reverse('login'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)


class EmailVerificationResendViewTests(TestCase):
    """17.7.3: resend at most once every 2 minutes (RF63)."""

    def setUp(self):
        self.user = create_user()
        self.url = reverse('verify_email_resend')
        self.client.force_login(self.user)

    def test_get_is_not_allowed(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(len(mail.outbox), 0)

    def test_login_is_required(self):
        self.client.logout()
        response = self.client.post(self.url)
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
        )
        self.assertEqual(len(mail.outbox), 0)

    def test_post_sends_new_link_and_returns_to_next(self):
        next_url = reverse('account_list')
        response = self.client.post(self.url, {'next': next_url}, follow=True)
        self.assertRedirects(response, next_url)
        self.assertContains(
            response,
            'Enviamos um novo link de confirmação para maria@example.com.',
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['maria@example.com'])
        self.assertIsNotNone(link_path(mail.outbox[0]))
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.verification_sent_at)

    def test_second_request_within_two_minutes_is_refused(self):
        self.client.post(self.url)
        response = self.client.post(self.url, follow=True)
        self.assertEqual(len(mail.outbox), 1)
        self.assertContains(response, 'Acabamos de enviar um link. Aguarde')
        self.assertContains(response, 'segundos para pedir outro.')

    def test_request_after_two_minutes_is_sent(self):
        User.objects.filter(pk=self.user.pk).update(
            verification_sent_at=timezone.now() - timedelta(seconds=121),
        )
        self.client.post(self.url)
        self.assertEqual(len(mail.outbox), 1)

    def test_unsafe_next_goes_to_dashboard(self):
        response = self.client.post(
            self.url, {'next': 'https://evil.example.com/'},
        )
        self.assertRedirects(
            response, reverse('dashboard'), fetch_redirect_response=False,
        )

    def test_verified_user_gets_info_and_no_email(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=True)
        response = self.client.post(self.url, follow=True)
        self.assertEqual(len(mail.outbox), 0)
        self.assertContains(response, 'Seu e-mail já está confirmado.')

    def test_failure_shows_error_and_allows_retry(self):
        with (
            mock.patch(SEND_PATH, side_effect=smtplib.SMTPException('down')),
            self.assertLogs('users.emails', 'ERROR'),
        ):
            response = self.client.post(self.url, follow=True)
        self.assertContains(
            response, 'Não conseguimos enviar o e-mail de confirmação.',
        )
        self.user.refresh_from_db()
        self.assertIsNone(self.user.verification_sent_at)


class EmailVerificationNoticeTests(TestCase):
    """17.7.4: the notice shows only to unverified users (RF63)."""

    def test_notice_shows_only_while_unverified(self):
        user = create_user()
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'data-email-verification-notice')
        self.assertContains(response, 'Confirme seu e-mail:')
        self.assertContains(response, 'maria@example.com')
        self.assertContains(response, reverse('verify_email_resend'))

        User.objects.filter(pk=user.pk).update(email_verified=True)
        response = self.client.get(reverse('dashboard'))
        self.assertNotContains(response, 'data-email-verification-notice')
        self.assertNotContains(response, reverse('verify_email_resend'))

    def test_notice_in_english(self):
        user = create_user()
        set_language(user, 'en-gb')
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Confirm your email:')
        self.assertContains(response, 'Resend link')


class EmailLanguageTests(TestCase):
    """17.7.4: e-mails follow the profile language (RF66)."""

    def setUp(self):
        self.user = create_user()
        set_language(self.user, 'en-gb')

    def test_verification_email_in_english_without_request(self):
        self.assertTrue(send_verification_email(self.user))
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Confirm your email on Finanpy')
        self.assertIn('Hello, Maria!', message.body)
        self.assertIn(f'{settings.SITE_URL}/verify-email/', message.body)
        html = message.alternatives[0][0]
        self.assertIn('lang="en-gb"', html)
        self.assertIn('Confirm email', html)

    def test_welcome_email_in_english(self):
        self.assertTrue(send_welcome_email(self.user))
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Welcome to Finanpy')
        self.assertIn('Welcome to Finanpy, Maria!', message.body)
        self.assertIn('Create a category', message.body)
        self.assertIn('Go to the dashboard', message.alternatives[0][0])

    def test_send_failure_returns_false_and_logs(self):
        with (
            mock.patch(SEND_PATH, side_effect=smtplib.SMTPException('down')),
            self.assertLogs('users.emails', 'ERROR') as logs,
        ):
            self.assertFalse(send_welcome_email(self.user))
        self.assertIn('welcome', logs.output[0])


class UserAdminEmailVerifiedTests(TestCase):
    """17.2.2: email_verified in the admin list and filter."""

    def test_changelist_shows_and_filters_email_verified(self):
        admin = User.objects.create_superuser(
            email='admin@example.com', password=PASSWORD, email_verified=True,
            terms_version=settings.TERMS_VERSION,
        )
        create_user()
        self.client.force_login(admin)
        url = reverse('admin:users_user_changelist')
        response = self.client.get(url, {'email_verified__exact': '0'})
        self.assertEqual(response.status_code, 200)
        changelist = response.context['cl']
        self.assertIn('email_verified', changelist.list_display)
        self.assertIn('email_verified', changelist.list_filter)
        self.assertEqual(
            [user.email for user in changelist.result_list],
            ['maria@example.com'],
        )


class EmailVerifiedMigrationTests(TransactionTestCase):
    """17.7.4: the migration marks existing users as confirmed (RF67)."""

    before = [('users', '0001_initial')]
    after = [
        ('users', '0002_user_email_verified_user_email_verified_at_and_more'),
    ]

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_existing_users_are_verified_and_new_ones_are_not(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old_apps = executor.loader.project_state(self.before).apps
        old_user = old_apps.get_model('users', 'User').objects.create(
            email='antiga@example.com',
        )

        executor = MigrationExecutor(connection)
        executor.migrate(self.after)
        new_apps = executor.loader.project_state(self.after).apps
        user_model = new_apps.get_model('users', 'User')
        migrated = user_model.objects.get(pk=old_user.pk)
        self.assertTrue(migrated.email_verified)
        self.assertIsNotNone(migrated.email_verified_at)
        self.assertEqual(len(mail.outbox), 0)
        new_user = user_model.objects.create(email='nova@example.com')
        self.assertFalse(new_user.email_verified)
        self.assertIsNone(new_user.email_verified_at)


# Account security and privacy (PRD Sprint 18, RF76-RF86, RNF28).

RESET_LINK_RE = re.compile(r'https?://\S+/reset/[^/\s]+/[^/\s]+/')
EMAIL_CHANGE_LINK_RE = re.compile(r'https?://\S+/profile/email/confirm/\S+/')
RESET_DONE_MESSAGE = (
    'Se houver uma conta com este e-mail, enviamos um link para criar uma '
    'nova senha.'
)
RATE_LIMITED_MESSAGE = (
    'Muitas tentativas em pouco tempo. Tente novamente em alguns minutos.'
)
LOGIN_BLOCKED_MESSAGE = (
    'Muitas tentativas de acesso. Tente novamente em alguns minutos ou use '
    "'Esqueci minha senha'."
)
NEW_PASSWORD = 'Outra-Senha-Forte-2027!'


def found_path(pattern, message):
    match = pattern.search(message.body)
    return urlsplit(match.group(0)).path if match else None


def emails_to(address):
    return [message for message in mail.outbox if address in message.to]


def later(seconds):
    """Patch the rate limit clock `seconds` into the future."""
    return mock.patch(
        'core.ratelimit._now', return_value=time.time() + seconds,
    )


class PasswordResetTests(TestCase):
    """18.8.1: password reset (RF76-RF77)."""

    def setUp(self):
        cache.clear()
        self.user = create_user()
        self.url = reverse('password_reset')

    def request_link(self, email='maria@example.com'):
        response = self.client.post(self.url, {'email': email})
        self.assertRedirects(response, reverse('password_reset_done'))
        return found_path(RESET_LINK_RE, mail.outbox[-1])

    def set_new_password(self, path, client=None, password=NEW_PASSWORD):
        client = client or self.client
        response = client.get(path)
        self.assertEqual(response.status_code, 302)
        return client.post(
            response['Location'],
            {'new_password1': password, 'new_password2': password},
        )

    def test_login_page_links_to_password_reset(self):
        response = self.client.get(reverse('login'))
        self.assertContains(response, self.url)
        self.assertContains(response, 'Esqueci minha senha')

    def test_same_answer_with_and_without_account(self):
        pages = []
        for email in ('maria@example.com', 'ninguem@example.com'):
            response = self.client.post(
                self.url, {'email': email}, follow=True,
            )
            self.assertRedirects(response, reverse('password_reset_done'))
            self.assertContains(response, RESET_DONE_MESSAGE)
            # Same page apart from the CSRF token of the language switcher.
            pages.append(re.sub(
                r'name="csrfmiddlewaretoken" value="[^"]+"', '',
                response.content.decode(),
            ))
        self.assertEqual(pages[0], pages[1])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['maria@example.com'])

    def test_email_has_text_and_html_with_link(self):
        path = self.request_link()
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Crie uma nova senha no Finanpy')
        self.assertEqual(message.from_email, settings.DEFAULT_FROM_EMAIL)
        self.assertIsNotNone(path)
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, 'text/html')
        self.assertIn(path, html)
        self.assertIn('O link vale 60 minutos', message.body)
        self.assertIn('/terms/', html)
        self.assertIn('/privacy/', message.body)

    def test_email_uses_profile_language(self):
        set_language(self.user, 'en-gb')
        self.request_link()
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Create a new password on Finanpy')
        self.assertIn('Hello, Maria!', message.body)
        self.assertIn('lang="en-gb"', message.alternatives[0][0])

    def test_link_is_valid_for_one_hour(self):
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 3600)
        path = self.request_link()
        with mock.patch(
            'django.contrib.auth.tokens.PasswordResetTokenGenerator._now',
            return_value=datetime.now() + timedelta(seconds=3601),
        ):
            response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-reset-invalid')
        self.assertContains(response, 'Pedir novo link')

        with mock.patch(
            'django.contrib.auth.tokens.PasswordResetTokenGenerator._now',
            return_value=datetime.now() + timedelta(seconds=3500),
        ):
            response = self.client.get(path)
        self.assertEqual(response.status_code, 302)

    def test_new_password_works_and_link_is_single_use(self):
        path = self.request_link()
        response = self.set_new_password(path)
        self.assertRedirects(
            response, reverse('password_reset_complete'),
            fetch_redirect_response=False,
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))

        response = self.client.get(path)
        self.assertContains(response, 'data-reset-invalid')

    def test_redirects_to_login_with_message(self):
        path = self.request_link()
        self.set_new_password(path)
        response = self.client.get(
            reverse('password_reset_complete'), follow=True,
        )
        self.assertRedirects(response, reverse('login'))
        self.assertContains(
            response, 'Senha alterada. Entre com a nova senha.',
        )

    def test_weak_password_is_rejected(self):
        path = self.request_link()
        response = self.set_new_password(path, password='123')
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_old_sessions_are_ended(self):
        other_device = self.client_class()
        other_device.force_login(self.user)
        self.assertEqual(
            other_device.get(reverse('dashboard')).status_code, 200,
        )
        path = self.request_link()
        self.set_new_password(path)
        response = other_device.get(reverse('dashboard'))
        self.assertRedirects(
            response, f'{reverse("login")}?next={reverse("dashboard")}',
        )

    def test_logged_in_requester_keeps_the_session(self):
        self.client.force_login(self.user)
        path = self.request_link()
        self.set_new_password(path)
        self.assertEqual(
            self.client.get(reverse('dashboard')).status_code, 200,
        )

    def test_unverified_email_becomes_verified_with_welcome(self):
        self.assertFalse(self.user.email_verified)
        path = self.request_link()
        mail.outbox.clear()
        self.set_new_password(path)
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)
        self.assertIsNotNone(self.user.email_verified_at)
        subjects = [message.subject for message in mail.outbox]
        self.assertIn('Boas-vindas ao Finanpy', subjects)
        self.assertIn('Sua senha do Finanpy foi alterada', subjects)

    def test_verified_user_gets_only_the_alert(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=True)
        path = self.request_link()
        mail.outbox.clear()
        self.set_new_password(path)
        self.assertEqual(len(mail.outbox), 1)
        alert = mail.outbox[0]
        self.assertEqual(alert.subject, 'Sua senha do Finanpy foi alterada')
        self.assertEqual(alert.to, ['maria@example.com'])
        self.assertIn(reverse('password_reset'), alert.body)

    def test_alert_shows_time_in_profile_time_zone(self):
        Profile.objects.filter(user=self.user).update(timezone='Asia/Tokyo')
        moment = datetime(2026, 12, 19, 15, 30, tzinfo=UTC)
        with mock.patch('users.emails.timezone.now', return_value=moment):
            send_password_changed_email(self.user)
        # 15:30 UTC is 00:30 of the next day in Tokyo.
        body = mail.outbox[0].body
        self.assertIn('20', body)
        self.assertIn('00:30', body)
        self.assertNotIn('15:30', body)

    def test_inactive_or_unknown_users_get_no_email(self):
        create_user(email='inativo@example.com', is_active=False)
        self.client.post(self.url, {'email': 'inativo@example.com'})
        self.assertEqual(len(mail.outbox), 0)

    def test_footer_is_shown(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'data-public-footer')


class PasswordChangeTests(TestCase):
    """18.8.2: password change in the profile (RF78)."""

    def setUp(self):
        self.user = create_user()
        self.url = reverse('password_change')
        self.client.force_login(self.user)

    def data(self, old=PASSWORD):
        return {
            'old_password': old,
            'new_password1': NEW_PASSWORD,
            'new_password2': NEW_PASSWORD,
        }

    def test_login_is_required(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')

    def test_change_keeps_session_ends_others_and_alerts(self):
        other_device = self.client_class()
        other_device.force_login(self.user)
        response = self.client.post(self.url, self.data(), follow=True)
        self.assertRedirects(response, reverse('profile'))
        self.assertContains(response, 'Senha alterada com sucesso.')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(NEW_PASSWORD))
        self.assertEqual(
            self.client.get(reverse('dashboard')).status_code, 200,
        )
        self.assertEqual(
            other_device.get(reverse('dashboard')).status_code, 302,
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].subject, 'Sua senha do Finanpy foi alterada',
        )

    def test_wrong_current_password_is_refused(self):
        response = self.client.post(self.url, self.data(old='errada'))
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'old_password',
            'A senha atual está incorreta. Digite-a novamente.',
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))
        self.assertEqual(len(mail.outbox), 0)


class EmailChangeTests(TestCase):
    """18.8.2: e-mail change (RF79, RF82)."""

    def setUp(self):
        self.user = create_user(email_verified=True)
        self.url = reverse('email_change')
        self.client.force_login(self.user)

    def request_change(self, email='nova@example.com', password=PASSWORD):
        return self.client.post(
            self.url, {'new_email': email, 'password': password},
        )

    def confirm_path(self):
        return found_path(EMAIL_CHANGE_LINK_RE, mail.outbox[-1])

    def test_login_is_required(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')

    def test_wrong_password_is_refused(self):
        response = self.request_change(password='errada')
        self.assertFormError(
            response.context['form'], 'password', 'Senha incorreta.',
        )
        self.user.refresh_from_db()
        self.assertEqual(self.user.pending_email, '')
        self.assertEqual(len(mail.outbox), 0)

    def test_email_in_use_is_refused(self):
        create_user(email='joao@example.com')
        for email in ('joao@example.com', 'JOAO@Example.com'):
            with self.subTest(email=email):
                response = self.request_change(email=email)
                self.assertFormError(
                    response.context['form'], 'new_email',
                    DUPLICATE_EMAIL_MESSAGE,
                )
        self.assertEqual(len(mail.outbox), 0)

    def test_same_email_is_refused(self):
        response = self.request_change(email='maria@example.com')
        self.assertFormError(
            response.context['form'], 'new_email',
            'Este já é o e-mail da sua conta.',
        )

    def test_request_sends_link_to_new_address_and_keeps_old_login(self):
        response = self.request_change(email='  Nova@Example.com ')
        self.assertRedirects(response, reverse('profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')
        self.assertEqual(self.user.pending_email, 'nova@example.com')
        self.assertIsNotNone(self.user.email_change_sent_at)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['nova@example.com'])
        self.assertEqual(
            message.subject, 'Confirme seu novo e-mail no Finanpy',
        )
        self.assertIsNotNone(self.confirm_path())

        profile = self.client.get(reverse('profile'))
        self.assertContains(
            profile, 'Aguardando confirmação de nova@example.com',
        )
        self.assertContains(profile, reverse('email_change_cancel'))

        self.client.logout()
        self.assertTrue(self.client.login(
            username='maria@example.com', password=PASSWORD,
        ))
        self.client.logout()
        self.assertFalse(self.client.login(
            username='nova@example.com', password=PASSWORD,
        ))

    def test_confirmation_changes_email_and_alerts_old_address(self):
        self.request_change()
        path = self.confirm_path()
        mail.outbox.clear()
        anonymous = self.client_class()
        response = anonymous.get(path, follow=True)
        self.assertRedirects(response, reverse('login'))
        self.assertContains(response, 'E-mail alterado para nova@example.com.')

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'nova@example.com')
        self.assertEqual(self.user.pending_email, '')
        self.assertTrue(self.user.email_verified)

        self.assertEqual(len(mail.outbox), 1)
        alert = mail.outbox[0]
        self.assertEqual(alert.to, ['maria@example.com'])
        self.assertEqual(
            alert.subject, 'O e-mail da sua conta no Finanpy foi alterado',
        )
        self.assertIn('no***@example.com', alert.body)
        self.assertNotIn('nova@example.com', alert.body)
        self.assertIn(reverse('password_reset'), alert.body)

        # The session survives the change and the login uses the new e-mail.
        self.assertEqual(
            self.client.get(reverse('dashboard')).status_code, 200,
        )
        self.assertTrue(anonymous.login(
            username='nova@example.com', password=PASSWORD,
        ))
        self.assertFalse(self.client_class().login(
            username='maria@example.com', password=PASSWORD,
        ))

    def test_logged_in_confirmation_goes_to_profile(self):
        self.request_change()
        response = self.client.get(self.confirm_path())
        self.assertRedirects(response, reverse('profile'))

    def test_link_is_single_use(self):
        self.request_change()
        path = self.confirm_path()
        self.client.get(path)
        response = self.client.get(path)
        self.assertTemplateUsed(response, 'users/email_change_invalid.html')
        self.assertContains(response, 'Link inválido')

    def test_cancel_clears_pending_and_invalidates_link(self):
        self.request_change()
        path = self.confirm_path()
        response = self.client.post(
            reverse('email_change_cancel'), follow=True,
        )
        self.assertRedirects(response, reverse('profile'))
        self.assertContains(response, 'Troca de e-mail cancelada.')
        self.user.refresh_from_db()
        self.assertEqual(self.user.pending_email, '')

        response = self.client.get(path)
        self.assertTemplateUsed(response, 'users/email_change_invalid.html')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')

    def test_cancel_requires_post(self):
        response = self.client.get(reverse('email_change_cancel'))
        self.assertEqual(response.status_code, 405)

    def test_token_invalid_after_password_change(self):
        self.request_change()
        path = self.confirm_path()
        self.user.refresh_from_db()
        self.user.set_password(NEW_PASSWORD)
        self.user.save()
        response = self.client_class().get(path)
        self.assertTemplateUsed(response, 'users/email_change_invalid.html')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')

    def test_new_request_replaces_the_previous_one(self):
        self.request_change(email='primeira@example.com')
        first = self.confirm_path()
        User.objects.filter(pk=self.user.pk).update(
            email_change_sent_at=timezone.now() - timedelta(minutes=3),
        )
        self.request_change(email='segunda@example.com')
        response = self.client.get(first)
        self.assertTemplateUsed(response, 'users/email_change_invalid.html')
        self.client.get(self.confirm_path())
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'segunda@example.com')

    def test_expired_link_is_refused(self):
        self.request_change()
        path = self.confirm_path()
        with mock.patch.object(
            EmailVerificationTokenGenerator, '_now',
            return_value=datetime.now() + timedelta(days=3, seconds=1),
        ):
            response = self.client.get(path)
        self.assertContains(response, 'Este link expirou')

    def test_tampered_link_is_refused(self):
        for token in ('abc', 'xx.1-2', 'MQ.abc-def'):
            with self.subTest(token=token):
                response = self.client.get(
                    reverse('email_change_confirm', args=[token]),
                )
                self.assertContains(response, 'Link inválido')

    def test_address_taken_before_confirmation(self):
        self.request_change()
        path = self.confirm_path()
        create_user(email='nova@example.com')
        response = self.client.get(path)
        self.assertContains(response, 'E-mail indisponível')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')
        self.assertEqual(self.user.pending_email, '')

    def test_unverified_user_becomes_verified_with_welcome(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=False)
        self.request_change()
        path = self.confirm_path()
        mail.outbox.clear()
        self.client.get(path)
        self.user.refresh_from_db()
        self.assertTrue(self.user.email_verified)
        subjects = [message.subject for message in mail.outbox]
        self.assertIn('Boas-vindas ao Finanpy', subjects)

    def test_mask_email(self):
        self.assertEqual(mask_email('novo@exemplo.com'), 'no***@exemplo.com')
        self.assertEqual(mask_email('ab@exemplo.com'), 'a***@exemplo.com')


class LoginBlockTests(TestCase):
    """18.8.3: brute force block of the login (RF80, RNF28)."""

    def setUp(self):
        cache.clear()
        self.user = create_user()
        self.url = reverse('login')

    def attempt(self, email='maria@example.com', password='errada', **extra):
        return self.client.post(
            self.url, {'username': email, 'password': password}, **extra,
        )

    def fail(self, times, email='maria@example.com', **extra):
        for _ in range(times):
            response = self.attempt(email=email, **extra)
            self.assertContains(response, escape(INVALID_LOGIN_MESSAGE))

    def assert_blocked(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], None, LOGIN_BLOCKED_MESSAGE,
        )
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_five_failures_block_the_email(self):
        self.fail(5)
        with self.assertLogs('users.backends', 'WARNING') as logs:
            response = self.attempt(password=PASSWORD)
        self.assert_blocked(response)
        self.assertIn('email=maria@example.com', logs.output[0])
        self.assertIn('ip=127.0.0.1', logs.output[0])

    def test_four_failures_do_not_block(self):
        self.fail(4)
        response = self.attempt(password=PASSWORD)
        self.assertRedirects(response, reverse('dashboard'))

    def test_same_message_for_unknown_email(self):
        self.fail(5, email='ninguem@example.com')
        with self.assertLogs('users.backends', 'WARNING'):
            response = self.attempt(email='ninguem@example.com')
        self.assert_blocked(response)

    def test_block_ends_after_the_window(self):
        self.fail(5)
        with self.assertLogs('users.backends', 'WARNING'):
            self.assert_blocked(self.attempt(password=PASSWORD))
        with later(15 * 60 - 5), self.assertLogs('users.backends', 'WARNING'):
            self.assert_blocked(self.attempt(password=PASSWORD))
        with later(15 * 60 + 1):
            response = self.attempt(password=PASSWORD)
        self.assertRedirects(response, reverse('dashboard'))

    def test_right_login_clears_the_email_counter(self):
        self.fail(4)
        self.assertRedirects(
            self.attempt(password=PASSWORD), reverse('dashboard'),
        )
        self.client.logout()
        self.fail(4)
        self.assertRedirects(
            self.attempt(password=PASSWORD), reverse('dashboard'),
        )

    def test_twenty_failures_block_the_ip(self):
        for index in range(20):
            self.attempt(email=f'pessoa{index}@example.com')
        with self.assertLogs('users.backends', 'WARNING'):
            response = self.attempt(password=PASSWORD)
        self.assert_blocked(response)
        other_ip = self.client.post(
            self.url,
            {'username': 'maria@example.com', 'password': PASSWORD},
            REMOTE_ADDR='10.0.0.2',
        )
        self.assertRedirects(other_ip, reverse('dashboard'))

    def test_forged_forwarded_for_is_ignored_without_proxy(self):
        self.assertFalse(settings.BEHIND_PROXY)
        for index in range(20):
            self.attempt(
                email=f'pessoa{index}@example.com',
                HTTP_X_FORWARDED_FOR=f'203.0.113.{index}',
            )
        with self.assertLogs('users.backends', 'WARNING'):
            response = self.attempt(
                password=PASSWORD, HTTP_X_FORWARDED_FOR='198.51.100.7',
            )
        self.assert_blocked(response)

    def test_admin_login_is_blocked_too(self):
        admin_url = reverse('admin:login')
        User.objects.create_superuser(
            email='admin@example.com', password=PASSWORD,
            terms_version=settings.TERMS_VERSION,
        )
        for _ in range(5):
            self.client.post(
                admin_url,
                {'username': 'admin@example.com', 'password': 'errada'},
            )
        with self.assertLogs('users.backends', 'WARNING'):
            response = self.client.post(
                admin_url,
                {'username': 'Admin@Example.com', 'password': PASSWORD},
            )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, escape(LOGIN_BLOCKED_MESSAGE))
        self.assertNotIn(SESSION_KEY, self.client.session)


class SendingLimitTests(TestCase):
    """18.8.3: password reset, sign up and e-mail change limits (RF81)."""

    def setUp(self):
        cache.clear()

    def test_password_reset_once_every_two_minutes_per_email(self):
        create_user()
        url = reverse('password_reset')
        for _ in range(2):
            response = self.client.post(url, {'email': 'maria@example.com'})
            self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        with later(2 * 60 + 1):
            self.client.post(url, {'email': 'maria@example.com'})
        self.assertEqual(len(mail.outbox), 2)

    def test_password_reset_ten_per_hour_per_ip(self):
        url = reverse('password_reset')
        for index in range(10):
            response = self.client.post(
                url, {'email': f'pessoa{index}@example.com'},
            )
            self.assertRedirects(response, reverse('password_reset_done'))
        response = self.client.post(url, {'email': 'outra@example.com'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RATE_LIMITED_MESSAGE)
        self.assertContains(response, 'notice-warning')

    def test_signup_five_per_hour_per_ip(self):
        url = reverse('signup')
        for index in range(5):
            self.client.post(
                url, signup_data(email=f'pessoa{index}@example.com'),
            )
            self.client.logout()
        response = self.client.post(
            url, signup_data(email='sexta@example.com'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RATE_LIMITED_MESSAGE)
        self.assertFalse(User.objects.filter(email='sexta@example.com').exists())
        self.assertEqual(User.objects.count(), 5)

    def test_email_change_once_every_two_minutes_per_user(self):
        user = create_user()
        self.client.force_login(user)
        url = reverse('email_change')
        self.client.post(
            url, {'new_email': 'nova@example.com', 'password': PASSWORD},
        )
        response = self.client.post(
            url, {'new_email': 'outra@example.com', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, RATE_LIMITED_MESSAGE)
        self.assertEqual(len(mail.outbox), 1)
        user.refresh_from_db()
        self.assertEqual(user.pending_email, 'nova@example.com')


class TermsAcceptanceTests(TestCase):
    """18.8.4: terms acceptance (RF84)."""

    def setUp(self):
        cache.clear()

    def test_signup_requires_accepting_the_terms(self):
        data = signup_data()
        del data['accept_terms']
        response = self.client.post(reverse('signup'), data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'], 'accept_terms',
            'Para criar a conta, aceite os Termos de uso e a Política de '
            'privacidade.',
        )
        self.assertFalse(User.objects.exists())

    def test_signup_records_terms_version_and_date(self):
        self.client.post(reverse('signup'), signup_data())
        user = User.objects.get(email='joao@example.com')
        self.assertEqual(user.terms_version, settings.TERMS_VERSION)
        self.assertIsNotNone(user.terms_accepted_at)

    def test_signup_page_links_terms_in_new_tab(self):
        response = self.client.get(reverse('signup'))
        self.assertContains(
            response, f'href="{reverse("terms")}" target="_blank"',
        )
        self.assertContains(
            response, f'href="{reverse("privacy")}" target="_blank"',
        )

    def test_old_version_redirects_to_accept_page(self):
        user = create_user(terms_version='2020-01-01')
        self.client.force_login(user)
        url = reverse('account_list')
        response = self.client.get(url)
        self.assertRedirects(
            response, f'{reverse("terms_accept")}?next={url}',
        )
        response = self.client.post(reverse('account_create'), {})
        self.assertRedirects(response, reverse('terms_accept'))

    def test_empty_version_redirects_too(self):
        user = create_user(terms_version='')
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith(
            reverse('terms_accept'),
        ))

    def test_accept_records_version_and_goes_to_next(self):
        user = create_user(terms_version='2020-01-01')
        self.client.force_login(user)
        accept_url = reverse('terms_accept')
        response = self.client.get(accept_url, {'next': '/accounts/'})
        self.assertContains(response, 'Atualizamos nossos termos')

        response = self.client.post(accept_url, {'next': '/accounts/'})
        self.assertFormError(
            response.context['form'], 'accept_terms',
            'Para continuar, aceite os Termos de uso e a Política de '
            'privacidade.',
        )
        response = self.client.post(
            accept_url, {'next': '/accounts/', 'accept_terms': 'on'},
        )
        self.assertRedirects(response, '/accounts/')
        user.refresh_from_db()
        self.assertEqual(user.terms_version, settings.TERMS_VERSION)
        self.assertIsNotNone(user.terms_accepted_at)
        self.assertEqual(self.client.get('/accounts/').status_code, 200)

    def test_accept_with_unsafe_next_goes_to_dashboard(self):
        user = create_user(terms_version='')
        self.client.force_login(user)
        response = self.client.post(
            reverse('terms_accept'),
            {'next': 'https://evil.example.com/', 'accept_terms': 'on'},
        )
        self.assertRedirects(response, reverse('dashboard'))

    def test_accept_page_redirects_when_already_accepted(self):
        self.client.force_login(create_user())
        response = self.client.get(reverse('terms_accept'))
        self.assertRedirects(response, reverse('dashboard'))

    def test_allowed_routes_without_acceptance(self):
        user = create_user(terms_version='')
        self.client.force_login(user)
        for name in ('terms', 'privacy', 'user_delete', 'terms_accept'):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
        response = self.client.get(verify_path(user))
        self.assertRedirects(
            response, reverse('dashboard'), fetch_redirect_response=False,
        )
        response = self.client.post(reverse('data_export'))
        self.assertEqual(response['Content-Type'], 'application/zip')
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('home'))

    def test_visitors_are_not_redirected(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)


class DataExportTests(TestCase):
    """18.8.5: data export (RF85)."""

    def setUp(self):
        self.user = create_user()
        self.other = create_user(email='joao@example.com', first_name='João')
        self.wallet = Account.objects.create(
            user=self.user, name='Carteira', is_main=True,
            initial_balance=Decimal('1234.56'),
        )
        self.euro = Account.objects.create(
            user=self.user, name='Conta Euro', currency=Currency.EUR,
        )
        salary = Category.objects.create(
            user=self.user, name='Salário', category_type=CategoryType.INCOME,
        )
        Transaction.objects.create(
            user=self.user, account=self.wallet, category=salary,
            description='Salário de dezembro', amount=Decimal('5000.50'),
            transaction_type=TransactionType.INCOME, date=date(2026, 12, 5),
        )
        Transfer.objects.create(
            user=self.user, from_account=self.wallet, to_account=self.euro,
            amount=Decimal('600.00'), received_amount=Decimal('100.00'),
            date=date(2026, 12, 6),
        )
        other_account = Account.objects.create(
            user=self.other, name='Conta do João', is_main=True,
        )
        other_category = Category.objects.create(
            user=self.other, name='Freela', category_type=CategoryType.INCOME,
        )
        Transaction.objects.create(
            user=self.other, account=other_account, category=other_category,
            description='Segredo do João', amount=Decimal('1.00'),
            transaction_type=TransactionType.INCOME,
        )
        self.url = reverse('data_export')
        self.client.force_login(self.user)

    def read_zip(self, response):
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        return {name: archive.read(name) for name in archive.namelist()}

    def rows(self, content):
        self.assertTrue(content.startswith(codecs.BOM_UTF8))
        return list(csv.reader(io.StringIO(content.decode('utf-8-sig'))))

    def test_post_returns_zip_named_with_today(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/zip')
        today = timezone.localdate().isoformat()
        self.assertEqual(
            response['Content-Disposition'],
            f'attachment; filename="finanpy-dados-{today}.zip"',
        )
        self.assertEqual(
            sorted(self.read_zip(response)),
            [
                'accounts.csv', 'categories.csv', 'profile.csv',
                'review.csv', 'transactions.csv', 'transfers.csv',
            ],
        )

    def test_review_csv(self):
        moderated_at = datetime(2026, 12, 10, 15, 30, tzinfo=UTC)
        Review.objects.create(
            user=self.user, rating=4, comment='Ótimo, "recomendo", muito.',
            allow_publish=True, status=ReviewStatus.APPROVED,
            moderated_at=moderated_at,
        )
        Review.objects.create(
            user=self.other, rating=1, comment='Avaliação do João aqui.',
        )
        rows = self.rows(self.read_zip(self.client.post(self.url))[
            'review.csv'
        ])
        self.assertEqual(rows[0], [
            'rating', 'comment', 'allow_publish', 'status', 'moderated_at',
            'created_at', 'updated_at',
        ])
        self.assertEqual(len(rows), 2)
        record = dict(zip(*rows))
        self.assertEqual(record['rating'], '4')
        self.assertEqual(record['comment'], 'Ótimo, "recomendo", muito.')
        self.assertEqual(record['allow_publish'], 'true')
        self.assertEqual(record['status'], 'approved')
        self.assertEqual(record['moderated_at'], '2026-12-10T15:30:00+00:00')
        self.assertTrue(record['created_at'].endswith('+00:00'))

    def test_review_csv_without_review_has_only_the_header(self):
        rows = self.rows(self.read_zip(self.client.post(self.url))[
            'review.csv'
        ])
        self.assertEqual(len(rows), 1)

    def test_profile_csv_has_review_prompt_fields(self):
        profile = dict(zip(*self.rows(
            self.read_zip(self.client.post(self.url))['profile.csv'],
        )))
        self.assertEqual(profile['review_prompt_dismissed'], 'false')
        self.assertEqual(profile['review_prompt_snoozed_until'], '')
        self.assertEqual(profile['review_request_sent_at'], '')

    def test_csv_content_is_neutral(self):
        files = self.read_zip(self.client.post(self.url))
        accounts = self.rows(files['accounts.csv'])
        self.assertEqual(accounts[0][:5], [
            'id', 'name', 'bank_name', 'account_type', 'currency',
        ])
        wallet = accounts[1]
        self.assertEqual(wallet[1], 'Carteira')
        self.assertEqual(wallet[4], 'BRL')
        self.assertEqual(wallet[5], '1234.56')
        self.assertEqual(wallet[6], 'true')

        transactions = self.rows(files['transactions.csv'])
        header, row = transactions
        record = dict(zip(header, row))
        self.assertEqual(record['amount'], '5000.50')
        self.assertEqual(record['date'], '2026-12-05')
        self.assertEqual(record['description'], 'Salário de dezembro')
        self.assertEqual(record['account'], str(self.wallet.pk))

        transfers = dict(zip(*self.rows(files['transfers.csv'])))
        self.assertEqual(transfers['received_amount'], '100.00')

        profile = dict(zip(*self.rows(files['profile.csv'])))
        self.assertEqual(profile['email'], 'maria@example.com')
        self.assertEqual(profile['language'], 'pt-br')
        self.assertEqual(profile['terms_version'], settings.TERMS_VERSION)

    def test_only_own_data(self):
        files = self.read_zip(self.client.post(self.url))
        everything = b''.join(files.values()).decode('utf-8-sig')
        self.assertNotIn('João', everything)
        self.assertNotIn('Segredo', everything)
        self.assertNotIn('Freela', everything)
        self.assertEqual(len(self.rows(files['accounts.csv'])), 3)

    def test_post_is_required(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)

    def test_login_is_required(self):
        self.client.logout()
        response = self.client.post(self.url)
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
            fetch_redirect_response=False,
        )


class UserDeleteTests(TestCase):
    """18.8.5: account deletion (RF86)."""

    def setUp(self):
        self.user = create_user()
        set_language(self.user, 'en-gb')
        self.other = create_user(email='joao@example.com')
        main = Account.objects.create(
            user=self.user, name='Carteira', is_main=True,
        )
        savings = Account.objects.create(user=self.user, name='Poupança')
        category = Category.objects.create(
            user=self.user, name='Mercado',
            category_type=CategoryType.EXPENSE,
        )
        Transaction.objects.create(
            user=self.user, account=main, category=category,
            description='Feira', amount=Decimal('50.00'),
            transaction_type=TransactionType.EXPENSE,
        )
        Transfer.objects.create(
            user=self.user, from_account=main, to_account=savings,
            amount=Decimal('10.00'), received_amount=Decimal('10.00'),
        )
        Account.objects.create(user=self.other, name='Conta do João')
        self.url = reverse('user_delete')
        self.client.force_login(self.user)

    def test_page_lists_what_will_be_deleted(self):
        set_language(self.user, 'pt-br')
        response = self.client.get(self.url)
        self.assertContains(response, 'Esta ação é irreversível.')
        self.assertContains(response, 'suas transferências')
        self.assertContains(response, 'Exporte seus dados no perfil.')
        self.assertContains(response, 'Excluir minha conta definitivamente')

    def test_wrong_password_is_refused(self):
        response = self.client.post(self.url, {'password': 'errada'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_staff_cannot_delete_here(self):
        User.objects.filter(pk=self.user.pk).update(is_staff=True)
        response = self.client.post(self.url, {'password': PASSWORD})
        self.assertRedirects(response, reverse('profile'))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        response = self.client.get(reverse('profile'))
        self.assertNotContains(response, f'href="{self.url}"')

    def test_deletes_everything_logs_out_and_emails(self):
        response = self.client.post(
            self.url, {'password': PASSWORD}, follow=True,
        )
        self.assertRedirects(response, reverse('home'))
        self.assertContains(response, 'Your account has been deleted.')
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertNotIn(SESSION_KEY, self.client.session)

        self.assertFalse(User.objects.filter(email='maria@example.com').exists())
        for model in (Account, Category, Transaction, Transfer, Profile):
            with self.subTest(model=model.__name__):
                self.assertFalse(
                    model.objects.exclude(user=self.other).exists(),
                )
        self.assertTrue(Account.objects.filter(user=self.other).exists())

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['maria@example.com'])
        self.assertEqual(message.subject, 'Your Finanpy account was deleted')
        self.assertIn('Hello, Maria!', message.body)

        self.assertFalse(self.client.login(
            username='maria@example.com', password=PASSWORD,
        ))

    def test_deletes_review_and_removes_it_from_home(self):
        """18.8.5 (case left for Sprint 19): the review goes with the user
        and leaves the home at once (RF74, RF86).
        """
        Review.objects.create(
            user=self.user, rating=5, comment='Avaliação da Maria aqui.',
            allow_publish=True, status=ReviewStatus.APPROVED,
            moderated_at=timezone.now(),
        )
        for number in range(3):
            author = create_user(
                email=f'autor{number}@example.com', first_name='Ana',
            )
            Review.objects.create(
                user=author, rating=4, comment=f'Outra avaliação {number}.',
                allow_publish=True, status=ReviewStatus.APPROVED,
            )
        self.assertContains(
            self.client.get(reverse('home')), 'Avaliação da Maria aqui.',
        )

        self.client.post(self.url, {'password': PASSWORD})

        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(
            Review.objects.filter(comment='Avaliação da Maria aqui.').exists()
        )
        self.assertEqual(Review.objects.count(), 3)
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, 'Avaliação da Maria aqui.')
        self.assertContains(response, 'Outra avaliação 0.')

    def test_login_is_required(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("login")}?next={self.url}')
