import re
import smtplib
from datetime import datetime, timedelta
from unittest import mock
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import SESSION_KEY, get_user_model
from django.core import mail
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.html import escape
from django.utils.http import urlsafe_base64_encode

from profiles.models import Profile
from users.emails import send_verification_email, send_welcome_email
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
    return User.objects.create_user(email=email, password=password, **extra)


def signup_data(**overrides):
    data = {
        'first_name': 'João',
        'last_name': 'Souza',
        'email': 'joao@example.com',
        'password1': PASSWORD,
        'password2': PASSWORD,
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
        self.assertRedirects(response, reverse('dashboard'))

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
