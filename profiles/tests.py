import datetime
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.models.signals import post_save
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Account
from categories.models import Category, CategoryType
from profiles.forms import ProfileForm, UserNameForm
from profiles.models import Profile, Theme
from profiles.onboarding import RECAP_SESSION_KEY, TIP_KEYS
from transactions.models import Transaction
from transfers.models import Transfer

User = get_user_model()

PASSWORD = 'Sup3r-Segura-2026!'
SUCCESS_MESSAGE = 'Perfil atualizado com sucesso.'
REQUIRED_MESSAGE = 'Este campo é obrigatório.'
INVALID_DATE_MESSAGE = 'Informe uma data válida.'


def create_user(email='maria@example.com', password=PASSWORD, **extra):
    extra.setdefault('first_name', 'Maria')
    extra.setdefault('last_name', 'Silva')
    # Terms accepted, or TermsAcceptanceMiddleware redirects (18.5.5).
    extra.setdefault('terms_version', settings.TERMS_VERSION)
    return User.objects.create_user(email=email, password=password, **extra)


def profile_data(**overrides):
    data = {
        'first_name': 'Mariana',
        'last_name': 'Souza',
        'phone': '(11) 98888-7777',
        'birth_date': '1990-05-20',
        'language': 'pt-br',
        'timezone': 'America/Sao_Paulo',
    }
    data.update(overrides)
    return data


class ProfileSignalTests(TestCase):
    """PRD 9.2.1: the post_save signal creates the Profile."""

    def test_create_user_creates_profile(self):
        user = create_user()
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_create_user_creates_exactly_one_profile(self):
        user = create_user()
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)

    def test_create_superuser_creates_profile(self):
        admin = User.objects.create_superuser(
            email='admin@example.com', password=PASSWORD,
        )
        self.assertEqual(Profile.objects.filter(user=admin).count(), 1)

    def test_new_profile_has_empty_phone_and_birth_date(self):
        profile = create_user().profile
        self.assertEqual(profile.phone, '')
        self.assertIsNone(profile.birth_date)

    def test_profile_is_reachable_through_related_name(self):
        user = create_user()
        self.assertEqual(user.profile, Profile.objects.get(user=user))

    def test_saving_existing_user_does_not_create_second_profile(self):
        user = create_user()
        profile_id = user.profile.pk
        user.first_name = 'Mariana'
        user.save()
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)
        self.assertEqual(Profile.objects.get(user=user).pk, profile_id)

    def test_saving_existing_user_keeps_profile_data(self):
        user = create_user()
        Profile.objects.filter(user=user).update(phone='11999990000')
        user.last_name = 'Oliveira'
        user.save()
        self.assertEqual(Profile.objects.get(user=user).phone, '11999990000')

    def test_each_user_gets_own_profile(self):
        create_user()
        create_user(email='joao@example.com')
        self.assertEqual(Profile.objects.count(), 2)
        self.assertEqual(User.objects.count(), 2)

    def test_raw_save_does_not_create_profile(self):
        # loaddata sends post_save with raw=True; the fixture is expected
        # to carry its own Profile rows, so the signal must skip them.
        user = create_user()
        user.profile.delete()
        post_save.send(sender=User, instance=user, created=True, raw=True)
        self.assertFalse(Profile.objects.filter(user=user).exists())

    def test_deleting_user_deletes_profile(self):
        user = create_user()
        user.delete()
        self.assertEqual(Profile.objects.count(), 0)

    def test_signup_view_creates_profile(self):
        response = self.client.post(reverse('signup'), {
            'first_name': 'João',
            'last_name': 'Souza',
            'email': 'joao@example.com',
            'password1': PASSWORD,
            'password2': PASSWORD,
            'accept_terms': 'on',
        })
        self.assertRedirects(response, reverse('dashboard'))
        user = User.objects.get(email='joao@example.com')
        self.assertEqual(Profile.objects.filter(user=user).count(), 1)

    def test_str_mentions_user(self):
        profile = create_user().profile
        self.assertEqual(str(profile), 'Perfil de maria@example.com')


class ProfileFormTests(TestCase):
    """PRD 9.2.2: form rules used by the profile page."""

    def test_user_name_form_requires_first_name(self):
        form = UserNameForm(data={'first_name': '', 'last_name': 'Silva'})
        self.assertFormError(form, 'first_name', REQUIRED_MESSAGE)

    def test_user_name_form_requires_last_name(self):
        form = UserNameForm(data={'first_name': 'Maria', 'last_name': ''})
        self.assertFormError(form, 'last_name', REQUIRED_MESSAGE)

    def test_user_name_form_does_not_expose_email(self):
        self.assertEqual(
            list(UserNameForm().fields), ['first_name', 'last_name'],
        )

    def test_profile_form_fields_are_optional(self):
        # Phone and birth date are optional; language and time zone are
        # preferences with a value always selected.
        form = ProfileForm(data={
            'phone': '',
            'birth_date': '',
            'language': 'pt-br',
            'timezone': 'America/Sao_Paulo',
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_profile_form_does_not_expose_user(self):
        self.assertEqual(
            list(ProfileForm().fields),
            ['phone', 'birth_date', 'language', 'timezone', 'theme'],
        )

    def test_profile_form_rejects_invalid_date(self):
        form = ProfileForm(data={'phone': '', 'birth_date': '2023-02-30'})
        self.assertFormError(form, 'birth_date', INVALID_DATE_MESSAGE)

    def test_birth_date_widget_is_html5_date(self):
        form = ProfileForm(
            instance=Profile(birth_date=datetime.date(1990, 5, 20)),
        )
        html = str(form['birth_date'])
        self.assertIn('type="date"', html)
        self.assertIn('value="1990-05-20"', html)


class ProfileUpdateViewTests(TestCase):
    """PRD 9.2.2: editing the profile updates User and Profile."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        Profile.objects.filter(user=cls.user).update(
            phone='(11) 91111-2222',
            birth_date=datetime.date(1985, 1, 15),
        )
        cls.other = create_user(
            email='joao@example.com', first_name='João', last_name='Souza',
        )
        Profile.objects.filter(user=cls.other).update(
            phone='(21) 93333-4444',
            birth_date=datetime.date(1970, 12, 31),
        )
        cls.url = reverse('profile')

    def setUp(self):
        self.client.force_login(self.user)

    def assert_user_unchanged(self):
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Maria')
        self.assertEqual(self.user.last_name, 'Silva')
        self.assertEqual(self.user.email, 'maria@example.com')

    def assert_profile_unchanged(self):
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.phone, '(11) 91111-2222')
        self.assertEqual(profile.birth_date, datetime.date(1985, 1, 15))

    # Access control -------------------------------------------------------

    def test_anonymous_get_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
        )

    def test_anonymous_post_redirects_to_login_and_changes_nothing(self):
        self.client.logout()
        response = self.client.post(self.url, profile_data())
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
        )
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    # GET ------------------------------------------------------------------

    def test_get_returns_200_with_template(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'profiles/profile_form.html')

    def test_get_context_has_both_forms_bound_to_current_user(self):
        response = self.client.get(self.url)
        user_form = response.context['user_form']
        profile_form = response.context['profile_form']
        self.assertIsInstance(user_form, UserNameForm)
        self.assertIsInstance(profile_form, ProfileForm)
        self.assertEqual(user_form.instance, self.user)
        self.assertEqual(profile_form.instance, self.user.profile)

    def test_get_renders_current_data(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'value="Maria"')
        self.assertContains(response, 'value="Silva"')
        self.assertContains(response, 'value="(11) 91111-2222"')
        self.assertContains(response, 'value="1985-01-15"')

    def test_get_does_not_render_other_user_data(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, 'joao@example.com')
        self.assertNotContains(response, '(21) 93333-4444')
        self.assertNotContains(response, '1970-12-31')

    def test_get_shows_email_read_only_without_name(self):
        response = self.client.get(self.url)
        self.assertContains(
            response,
            '<input type="email" id="profile-email" '
            'value="maria@example.com" '
            'class="form-input cursor-not-allowed text-ink-2" readonly '
            'aria-describedby="profile-email_helptext">',
            html=True,
        )
        self.assertNotContains(response, 'name="email"')
        self.assertContains(
            response, 'O e-mail é usado para entrar. Para trocá-lo, use',
        )

    # Valid POST -----------------------------------------------------------

    def test_valid_post_redirects_to_profile_page(self):
        response = self.client.post(self.url, profile_data())
        self.assertRedirects(response, self.url)

    def test_valid_post_updates_user_names(self):
        self.client.post(self.url, profile_data())
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Mariana')
        self.assertEqual(self.user.last_name, 'Souza')

    def test_valid_post_updates_profile(self):
        self.client.post(self.url, profile_data())
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.phone, '(11) 98888-7777')
        self.assertEqual(profile.birth_date, datetime.date(1990, 5, 20))

    def test_valid_post_shows_success_message(self):
        response = self.client.post(self.url, profile_data())
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertEqual(messages, [SUCCESS_MESSAGE])

    def test_valid_post_message_rendered_after_redirect(self):
        response = self.client.post(self.url, profile_data(), follow=True)
        self.assertContains(response, SUCCESS_MESSAGE)

    def test_valid_post_can_clear_optional_profile_fields(self):
        self.client.post(self.url, profile_data(phone='', birth_date=''))
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.phone, '')
        self.assertIsNone(profile.birth_date)

    def test_valid_post_does_not_create_extra_profile(self):
        self.client.post(self.url, profile_data())
        self.assertEqual(Profile.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Profile.objects.count(), 2)

    def test_post_ignores_email_field(self):
        response = self.client.post(
            self.url, profile_data(email='hacker@example.com'),
        )
        self.assertRedirects(response, self.url)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')
        self.assertFalse(
            User.objects.filter(email='hacker@example.com').exists(),
        )

    def test_post_ignores_privilege_fields(self):
        self.client.post(
            self.url,
            profile_data(is_staff='on', is_superuser='on', is_active=''),
        )
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)
        self.assertTrue(self.user.is_active)

    # Isolation ------------------------------------------------------------

    def test_post_only_edits_request_user(self):
        self.client.post(self.url, profile_data())
        self.other.refresh_from_db()
        other_profile = Profile.objects.get(user=self.other)
        self.assertEqual(self.other.first_name, 'João')
        self.assertEqual(self.other.last_name, 'Souza')
        self.assertEqual(other_profile.phone, '(21) 93333-4444')
        self.assertEqual(other_profile.birth_date, datetime.date(1970, 12, 31))

    def test_post_with_foreign_ids_cannot_touch_other_user(self):
        other_profile = Profile.objects.get(user=self.other)
        self.client.post(
            self.url,
            profile_data(
                id=other_profile.pk,
                user=self.other.pk,
                user_id=self.other.pk,
            ),
        )
        other_profile.refresh_from_db()
        self.assertEqual(other_profile.user, self.other)
        self.assertEqual(other_profile.phone, '(21) 93333-4444')
        own_profile = Profile.objects.get(user=self.user)
        self.assertEqual(own_profile.phone, '(11) 98888-7777')
        self.assertEqual(Profile.objects.count(), 2)

    def test_logged_in_as_other_user_edits_only_their_profile(self):
        self.client.force_login(self.other)
        self.client.post(self.url, profile_data(first_name='Joana'))
        self.other.refresh_from_db()
        self.assertEqual(self.other.first_name, 'Joana')
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    # Invalid POST ---------------------------------------------------------

    def test_empty_first_name_rerenders_with_error(self):
        response = self.client.post(self.url, profile_data(first_name=''))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'profiles/profile_form.html')
        self.assertFormError(
            response.context['user_form'], 'first_name', REQUIRED_MESSAGE,
        )
        self.assertContains(response, REQUIRED_MESSAGE)

    def test_empty_first_name_saves_neither_form(self):
        self.client.post(self.url, profile_data(first_name=''))
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    def test_empty_last_name_saves_neither_form(self):
        response = self.client.post(self.url, profile_data(last_name=''))
        self.assertFormError(
            response.context['user_form'], 'last_name', REQUIRED_MESSAGE,
        )
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    def test_invalid_date_rerenders_with_error(self):
        response = self.client.post(
            self.url, profile_data(birth_date='2023-02-30'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['profile_form'], 'birth_date',
            INVALID_DATE_MESSAGE,
        )
        self.assertContains(response, INVALID_DATE_MESSAGE)

    def test_invalid_date_saves_neither_form(self):
        self.client.post(self.url, profile_data(birth_date='não é data'))
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    def test_phone_too_long_saves_neither_form(self):
        response = self.client.post(self.url, profile_data(phone='9' * 21))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['profile_form'].errors['phone'])
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    def test_both_forms_invalid_reports_both_errors(self):
        response = self.client.post(
            self.url, profile_data(first_name='', birth_date='31/02/2023'),
        )
        self.assertFormError(
            response.context['user_form'], 'first_name', REQUIRED_MESSAGE,
        )
        self.assertFormError(
            response.context['profile_form'], 'birth_date',
            INVALID_DATE_MESSAGE,
        )
        self.assert_user_unchanged()
        self.assert_profile_unchanged()

    def test_invalid_post_keeps_submitted_values(self):
        response = self.client.post(
            self.url, profile_data(first_name='', phone='(11) 95555-0000'),
        )
        self.assertContains(response, 'value="(11) 95555-0000"')
        self.assertContains(response, 'value="Souza"')

    def test_invalid_post_shows_no_success_message(self):
        response = self.client.post(self.url, profile_data(first_name=''))
        self.assertEqual(list(get_messages(response.wsgi_request)), [])


class ProfileUpdateViewMissingProfileTests(TestCase):
    """PRD 9.2.2: the view recreates a missing Profile (get_or_create)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        Profile.objects.filter(user=cls.user).delete()
        cls.url = reverse('profile')

    def setUp(self):
        self.client.force_login(self.user)

    def test_get_creates_missing_profile(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Profile.objects.filter(user=self.user).count(), 1)

    def test_valid_post_creates_and_fills_missing_profile(self):
        response = self.client.post(self.url, profile_data())
        self.assertRedirects(response, self.url)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.phone, '(11) 98888-7777')
        self.assertEqual(profile.birth_date, datetime.date(1990, 5, 20))

    def test_repeated_get_keeps_single_profile(self):
        self.client.get(self.url)
        self.client.get(self.url)
        self.assertEqual(Profile.objects.filter(user=self.user).count(), 1)


class BalanceVisibilityToggleViewTests(TestCase):
    """Show/hide balances: Profile.hide_balances + toggle_balances view."""

    HIDDEN_LABEL = 'Saldo oculto'

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('toggle_balances')
        cls.user = create_user()
        Account.objects.create(
            user=cls.user, name='Nubank', initial_balance=Decimal('1234.56')
        )

    def setUp(self):
        self.client.force_login(self.user)

    def hide_balances(self):
        return Profile.objects.get(user=self.user).hide_balances

    def test_balances_are_visible_by_default(self):
        self.assertFalse(self.hide_balances())

    def test_post_toggles_preference(self):
        self.client.post(self.url)
        self.assertTrue(self.hide_balances())
        self.client.post(self.url)
        self.assertFalse(self.hide_balances())

    def test_get_is_not_allowed(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 405)
        self.assertFalse(self.hide_balances())

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.post(self.url)
        self.assertRedirects(
            response,
            f'{reverse("login")}?next={self.url}',
            fetch_redirect_response=False,
        )

    def test_redirects_to_safe_next_url(self):
        next_url = reverse('account_list')
        response = self.client.post(self.url, {'next': next_url})
        self.assertRedirects(response, next_url)

    def test_external_next_url_falls_back_to_dashboard(self):
        response = self.client.post(
            self.url, {'next': 'https://evil.example.com/'}
        )
        self.assertRedirects(response, reverse('dashboard'))

    def test_missing_next_redirects_to_dashboard(self):
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse('dashboard'))

    def test_creates_profile_when_missing(self):
        Profile.objects.filter(user=self.user).delete()
        self.client.post(self.url)
        self.assertTrue(self.hide_balances())

    def test_only_changes_own_profile(self):
        other = create_user(email='joao@example.com')
        self.client.post(self.url)
        self.assertFalse(Profile.objects.get(user=other).hide_balances)

    def test_dashboard_and_account_list_show_balances_by_default(self):
        for name in ('dashboard', 'account_list'):
            response = self.client.get(reverse(name))
            self.assertContains(response, 'R$ 1.234,56')
            self.assertContains(response, 'Ocultar saldos')
            self.assertNotContains(response, self.HIDDEN_LABEL)

    def test_dashboard_and_account_list_hide_balances(self):
        self.client.post(self.url)
        for name in ('dashboard', 'account_list'):
            response = self.client.get(reverse(name))
            self.assertNotContains(response, '1.234,56')
            self.assertContains(response, self.HIDDEN_LABEL)
            self.assertContains(response, 'Mostrar saldos')

    def test_dashboard_hides_month_totals(self):
        account = Account.objects.get(user=self.user)
        income = Category.objects.create(
            user=self.user, name='Salário', category_type=CategoryType.INCOME
        )
        expense = Category.objects.create(
            user=self.user, name='Mercado', category_type=CategoryType.EXPENSE
        )
        for category, amount in ((income, '789.10'), (expense, '456.20')):
            Transaction.objects.create(
                user=self.user,
                account=account,
                category=category,
                description='Lançamento',
                amount=Decimal(amount),
                transaction_type=category.category_type,
                date=timezone.localdate(),
            )
        url = reverse('dashboard')

        # Visible: each amount shows in its month card and in the
        # latest-transactions table; the result (332,90) in its card.
        response = self.client.get(url)
        self.assertContains(response, '789,10', count=2)
        self.assertContains(response, '456,20', count=2)
        self.assertContains(response, '332,90')

        # Hidden: only the table keeps the amounts; the cards are masked.
        self.client.post(self.url)
        response = self.client.get(url)
        self.assertContains(response, '789,10', count=1)
        self.assertContains(response, '456,20', count=1)
        self.assertNotContains(response, '332,90')
        self.assertContains(response, 'Valor oculto', count=3)


class LanguageUpdateViewTests(TestCase):
    """Sidebar language switcher (PRD RF38, RF39)."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('language_update')
        cls.user = create_user()

    def setUp(self):
        self.client.force_login(self.user)

    def language(self, user=None):
        return Profile.objects.get(user=user or self.user).language

    def test_profile_starts_in_portuguese_and_sao_paulo(self):
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.language, 'pt-br')
        self.assertEqual(profile.timezone, 'America/Sao_Paulo')

    def test_post_saves_language_and_cookie(self):
        next_url = reverse('account_list')
        response = self.client.post(
            self.url, {'language': 'en-gb', 'next': next_url},
        )
        self.assertRedirects(
            response, next_url, fetch_redirect_response=False,
        )
        self.assertEqual(self.language(), 'en-gb')
        cookie = response.cookies[settings.LANGUAGE_COOKIE_NAME]
        self.assertEqual(cookie.value, 'en-gb')

    def test_unknown_language_changes_nothing(self):
        response = self.client.post(self.url, {'language': 'de'})
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(self.language(), 'pt-br')
        self.assertNotIn(settings.LANGUAGE_COOKIE_NAME, response.cookies)

    def test_get_is_not_allowed(self):
        response = self.client.get(self.url, {'language': 'en-gb'})
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.language(), 'pt-br')

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.post(self.url, {'language': 'en-gb'})
        self.assertRedirects(
            response,
            f'{reverse("login")}?next={self.url}',
            fetch_redirect_response=False,
        )

    def test_external_next_url_falls_back_to_dashboard(self):
        response = self.client.post(
            self.url,
            {'language': 'en-gb', 'next': 'https://evil.example.com/'},
        )
        self.assertRedirects(
            response, reverse('dashboard'), fetch_redirect_response=False,
        )

    def test_creates_profile_when_missing(self):
        Profile.objects.filter(user=self.user).delete()
        self.client.post(self.url, {'language': 'en-gb'})
        self.assertEqual(self.language(), 'en-gb')

    def test_only_changes_own_profile(self):
        other = create_user(email='joao@example.com')
        self.client.post(self.url, {'language': 'en-gb'})
        self.assertEqual(self.language(other), 'pt-br')

    def test_sidebar_switcher_posts_to_profile_language(self):
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, f'action="{self.url}"')
        self.assertContains(response, 'aria-label="English (UK)"')
        self.assertContains(response, 'aria-label="Português (Brasil)"')
        self.assertContains(response, 'aria-current="true">PT</button>')

    def test_public_switcher_posts_to_set_language(self):
        self.client.logout()
        for name in ('home', 'login', 'signup'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(
                    response, f'action="{reverse("set_language")}"',
                )


class ProfilePreferencesTests(TestCase):
    """Language and time zone in the profile form (PRD RF38, RF41)."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('profile')
        cls.user = create_user()

    def setUp(self):
        self.client.force_login(self.user)

    def test_saves_language_and_time_zone(self):
        response = self.client.post(
            self.url,
            profile_data(language='en-gb', timezone='Europe/Dublin'),
        )
        self.assertRedirects(response, self.url)
        profile = Profile.objects.get(user=self.user)
        self.assertEqual(profile.language, 'en-gb')
        self.assertEqual(profile.timezone, 'Europe/Dublin')
        cookie = response.cookies[settings.LANGUAGE_COOKIE_NAME]
        self.assertEqual(cookie.value, 'en-gb')

    def test_rejects_unknown_language_and_time_zone(self):
        form = ProfileForm(data={
            'phone': '',
            'birth_date': '',
            'language': 'de',
            'timezone': 'Mars/Olympus_Mons',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('language', form.errors)
        self.assertIn('timezone', form.errors)

    def test_time_zone_choices_are_sorted_iana_names(self):
        field = ProfileForm().fields['timezone']
        names = [value for value, _label in field.choices]
        self.assertEqual(names, sorted(names))
        for name in ('America/Sao_Paulo', 'Europe/Dublin', 'UTC'):
            self.assertIn(name, names)

    def test_form_shows_preferences_section(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'Preferências')
        self.assertContains(response, 'name="language"')
        self.assertContains(
            response, '<option value="America/Sao_Paulo" selected>',
        )


class ThemeTests(TestCase):
    """Color theme saved in the profile (PRD RF54-RF55)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.url = reverse('theme_update')

    def setUp(self):
        self.client.force_login(self.user)

    def test_default_theme_is_system(self):
        self.assertEqual(self.user.profile.theme, Theme.SYSTEM)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'data-theme="system"')

    def test_visitors_get_system_theme(self):
        self.client.logout()
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'data-theme="system"')

    def test_post_saves_theme_and_returns_to_next(self):
        response = self.client.post(
            self.url, {'theme': 'dark', 'next': reverse('account_list')}
        )
        self.assertRedirects(response, reverse('account_list'))
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.theme, Theme.DARK)
        page = self.client.get(reverse('dashboard'))
        self.assertContains(page, 'data-theme="dark"')

    def test_unknown_theme_changes_nothing(self):
        self.client.post(self.url, {'theme': 'pink'})
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.theme, Theme.SYSTEM)

    def test_unsafe_next_falls_back_to_dashboard(self):
        response = self.client.post(
            self.url, {'theme': 'light', 'next': 'https://evil.example/'}
        )
        self.assertRedirects(response, reverse('dashboard'))

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_login_required(self):
        self.client.logout()
        response = self.client.post(self.url, {'theme': 'dark'})
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_switcher_marks_current_theme(self):
        Profile.objects.filter(user=self.user).update(theme=Theme.LIGHT)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'data-theme="light"')
        self.assertContains(
            response,
            'value="light" title="Claro" aria-label="Tema claro" '
            'class="segmented-item-active"',
        )

    def test_profile_form_saves_theme(self):
        data = profile_data(theme='dark')
        self.client.post(reverse('profile'), data)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.theme, Theme.DARK)

    def test_profile_form_rejects_unknown_theme(self):
        form = ProfileForm(data=profile_data(theme='pink'))
        self.assertIn('theme', form.errors)


class OnboardingMigrationTests(TransactionTestCase):
    """Migration 0005 marks existing profiles as done (PRD RF58)."""

    before = [('profiles', '0004_profile_theme')]
    after = [('profiles', '0005_profile_onboarding_completed')]

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_existing_profiles_skip_tutorial_and_new_ones_get_it(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old_apps = executor.loader.project_state(self.before).apps
        old_user = old_apps.get_model('users', 'User').objects.create(
            email='antiga@example.com',
        )
        old_apps.get_model('profiles', 'Profile').objects.create(
            user_id=old_user.pk,
        )

        executor = MigrationExecutor(connection)
        executor.migrate(self.after)
        new_apps = executor.loader.project_state(self.after).apps
        profile_model = new_apps.get_model('profiles', 'Profile')
        self.assertTrue(
            profile_model.objects.get(user_id=old_user.pk)
            .onboarding_completed
        )
        new_user = new_apps.get_model('users', 'User').objects.create(
            email='nova@example.com',
        )
        self.assertFalse(
            profile_model.objects.create(user_id=new_user.pk)
            .onboarding_completed
        )

    def test_existing_profiles_get_no_tips(self):
        before = [('profiles', '0005_profile_onboarding_completed')]
        after = [('profiles', '0006_profile_onboarding_bonus_seen_tips')]
        executor = MigrationExecutor(connection)
        executor.migrate(before)
        old_apps = executor.loader.project_state(before).apps
        user = old_apps.get_model('users', 'User').objects.create(
            email='antiga@example.com',
        )
        old_apps.get_model('profiles', 'Profile').objects.create(
            user_id=user.pk,
        )

        executor = MigrationExecutor(connection)
        executor.migrate(after)
        new_apps = executor.loader.project_state(after).apps
        profile = new_apps.get_model('profiles', 'Profile').objects.get(
            user_id=user.pk,
        )
        self.assertEqual(profile.seen_tips, list(TIP_KEYS))
        self.assertFalse(profile.onboarding_bonus)


class OnboardingTests(TestCase):
    """First-access tutorial in missions (PRD RF56-RF58)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.url = reverse('onboarding_update')

    def setUp(self):
        self.client.force_login(self.user)

    def create_account(self, user=None):
        return Account.objects.create(
            user=user or self.user, name='Nubank', is_main=True,
        )

    def create_category(self, user=None):
        return Category.objects.create(
            user=user or self.user,
            name='Mercado',
            category_type=CategoryType.EXPENSE,
        )

    def create_all(self):
        account = self.create_account()
        category = self.create_category()
        Transaction.objects.create(
            user=self.user,
            account=account,
            category=category,
            description='Feira',
            amount=Decimal('50.00'),
            transaction_type=CategoryType.EXPENSE,
            date=timezone.localdate(),
        )

    def steps(self, name):
        response = self.client.get(reverse(name))
        self.assertEqual(response.status_code, 200)
        return response.context['steps']

    def complete(self, tips_seen=False):
        Profile.objects.filter(user=self.user).update(
            onboarding_completed=True,
            seen_tips=list(TIP_KEYS) if tips_seen else [],
        )

    # Who sees it

    def test_new_user_has_tutorial_pending(self):
        self.assertFalse(self.user.profile.onboarding_completed)
        response = self.client.get(reverse('dashboard'))
        self.assertTrue(response.wsgi_request.onboarding_active)
        self.assertContains(response, 'id="onboarding-steps"')
        self.assertContains(response, 'Pular tutorial')

    def test_completed_tutorial_without_tips_renders_nothing(self):
        self.complete(tips_seen=True)
        for name in ('dashboard', 'account_list', 'account_create'):
            response = self.client.get(reverse(name))
            self.assertFalse(response.wsgi_request.onboarding_active)
            self.assertNotContains(response, 'onboarding-steps')

    def test_visitors_never_get_tutorial(self):
        self.client.logout()
        response = self.client.get(reverse('home'))
        self.assertFalse(response.wsgi_request.onboarding_active)
        self.assertNotContains(response, 'onboarding-steps')

    def test_dashboard_marks_tour_targets(self):
        response = self.client.get(reverse('dashboard'))
        for target in (
            'account-create', 'category-create', 'transaction-create',
            'balance',
        ):
            self.assertContains(response, f'data-tour="{target}"')

    # Steps by state and page

    def test_first_dashboard_welcomes_and_points_to_new_account(self):
        welcome, mission = self.steps('dashboard')
        self.assertEqual(welcome['mode'], 'center')
        self.assertEqual(welcome['title'], 'Bem-vindo ao Finanpy!')
        self.assertEqual(welcome['next_label'], 'Começar')
        self.assertEqual(mission['mode'], 'spotlight')
        self.assertEqual(mission['target'], 'account-create')
        self.assertEqual(mission['progress'], 'Missão 1 de 3')
        self.assertEqual(mission['link_url'], reverse('account_create'))
        self.assertFalse(mission['complete'])

    def test_mission_form_shows_docked_hint(self):
        (step,) = self.steps('account_create')
        self.assertEqual(step['mode'], 'dock')
        self.assertEqual(step['title'], 'Crie sua primeira conta')
        self.assertIn('Salvar', step['text'])
        self.assertEqual(step['link_url'], '')

    def test_after_account_the_next_mission_is_category(self):
        self.create_account()
        (step,) = self.steps('account_list')
        self.assertEqual(step['target'], 'category-create')
        self.assertEqual(step['progress'], 'Missão 2 de 3')
        self.assertEqual(step['link_url'], reverse('category_create'))

    def test_dashboard_skips_welcome_once_a_mission_is_done(self):
        self.create_account()
        self.create_category()
        (step,) = self.steps('dashboard')
        self.assertEqual(step['target'], 'transaction-create')
        self.assertEqual(step['progress'], 'Missão 3 de 3')

    def test_other_form_points_to_pending_mission(self):
        (step,) = self.steps('category_create')
        self.assertEqual(step['target'], 'account-create')
        self.assertEqual(step['link_url'], reverse('account_create'))

    def test_all_missions_done_dashboard_offers_to_complete(self):
        self.create_all()
        (step,) = self.steps('dashboard')
        self.assertEqual(step['mode'], 'spotlight')
        self.assertEqual(step['target'], 'balance')
        self.assertTrue(step['complete'])
        self.assertContains(
            self.client.get(reverse('dashboard')), 'value="complete"',
        )

    def test_all_missions_done_other_pages_link_to_dashboard(self):
        self.create_all()
        (step,) = self.steps('transaction_list')
        self.assertEqual(step['mode'], 'dock')
        self.assertEqual(step['link_url'], reverse('dashboard'))

    def test_other_users_data_does_not_count(self):
        other = create_user(email='joao@example.com')
        self.create_account(user=other)
        self.create_category(user=other)
        welcome, mission = self.steps('dashboard')
        self.assertEqual(mission['target'], 'account-create')

    def test_recap_after_restart_shows_done_missions_with_next(self):
        self.create_all()
        session = self.client.session
        session[RECAP_SESSION_KEY] = True
        session.save()
        steps = self.steps('dashboard')
        self.assertEqual(
            [step['target'] for step in steps],
            ['', 'account-create', 'category-create', 'transaction-create',
             'balance'],
        )
        for step in steps[1:4]:
            self.assertEqual(step['next_label'], 'Próximo')
            self.assertEqual(step['link_url'], '')
        self.assertTrue(steps[-1]['complete'])

    def test_recap_with_partial_progress_resumes_pending_mission(self):
        self.create_account()
        session = self.client.session
        session[RECAP_SESSION_KEY] = True
        session.save()
        steps = self.steps('dashboard')
        self.assertEqual(
            [step['target'] for step in steps],
            ['', 'account-create', 'category-create'],
        )
        self.assertEqual(steps[-1]['next_label'], '')

    def test_steps_in_english(self):
        Profile.objects.filter(user=self.user).update(language='en-gb')
        welcome, mission = self.steps('dashboard')
        self.assertEqual(welcome['title'], 'Welcome to Finanpy!')
        self.assertEqual(mission['progress'], 'Mission 1 of 3')
        self.assertEqual(mission['title'], 'Create your first account')
        self.assertContains(
            self.client.get(reverse('dashboard')), 'Skip tutorial',
        )

    # OnboardingUpdateView

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.post(self.url, {'action': 'skip'})
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
        )
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.onboarding_completed)

    def test_skip_closes_tutorial_and_returns_to_next(self):
        response = self.client.post(
            self.url, {'action': 'skip', 'next': reverse('account_list')},
        )
        self.assertRedirects(response, reverse('account_list'))
        self.user.profile.refresh_from_db()
        self.assertTrue(self.user.profile.onboarding_completed)
        messages = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertEqual(messages, [
            'Tutorial encerrado. Você pode refazê-lo quando quiser no seu '
            'perfil.'
        ])

    def test_complete_closes_tutorial(self):
        self.create_all()
        response = self.client.post(
            self.url, {'action': 'complete', 'next': reverse('dashboard')},
        )
        self.assertRedirects(response, reverse('dashboard'))
        self.user.profile.refresh_from_db()
        self.assertTrue(self.user.profile.onboarding_completed)
        messages = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertEqual(messages, ['Tutorial concluído. Bom proveito!'])
        page = self.client.get(reverse('dashboard'))
        self.assertFalse(page.wsgi_request.onboarding_active)
        modes = {step['mode'] for step in page.context['steps']}
        self.assertEqual(modes, {'tip'})

    def test_unsafe_next_goes_to_dashboard(self):
        response = self.client.post(
            self.url, {'action': 'skip', 'next': 'https://evil.example/'},
        )
        self.assertRedirects(response, reverse('dashboard'))

    def test_restart_reopens_tutorial_with_recap(self):
        self.complete()
        response = self.client.post(self.url, {'action': 'restart'})
        self.assertRedirects(response, reverse('dashboard'))
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.onboarding_completed)
        self.assertTrue(self.client.session[RECAP_SESSION_KEY])

    def test_skip_clears_recap(self):
        self.client.post(self.url, {'action': 'restart'})
        self.client.post(self.url, {'action': 'skip'})
        self.assertNotIn(RECAP_SESSION_KEY, self.client.session)

    def test_unknown_action_changes_nothing(self):
        response = self.client.post(self.url, {'action': 'explode'})
        self.assertRedirects(response, reverse('dashboard'))
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.onboarding_completed)
        self.assertEqual(list(get_messages(response.wsgi_request)), [])

    def test_only_changes_request_user(self):
        other = create_user(email='joao@example.com')
        self.client.post(self.url, {'action': 'skip'})
        other.profile.refresh_from_db()
        self.assertFalse(other.profile.onboarding_completed)

    def test_profile_page_offers_restart(self):
        self.complete()
        response = self.client.get(reverse('profile'))
        self.assertContains(response, 'value="restart"')
        self.assertContains(response, 'Refazer tutorial')


class OnboardingBonusAndTipsTests(TestCase):
    """Bonus mission and contextual tips (PRD RF59-RF61)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.url = reverse('onboarding_update')

    def setUp(self):
        self.client.force_login(self.user)

    def profile(self):
        return Profile.objects.get(user=self.user)

    def set_profile(self, **fields):
        Profile.objects.filter(user=self.user).update(**fields)

    def create_basics(self):
        self.main = Account.objects.create(
            user=self.user, name='Nubank', is_main=True,
        )
        category = Category.objects.create(
            user=self.user,
            name='Mercado',
            category_type=CategoryType.EXPENSE,
        )
        Transaction.objects.create(
            user=self.user,
            account=self.main,
            category=category,
            description='Feira',
            amount=Decimal('50.00'),
            transaction_type=CategoryType.EXPENSE,
            date=timezone.localdate(),
        )

    def create_savings(self):
        return Account.objects.create(user=self.user, name='Poupança')

    def create_transfer(self, to_account):
        Transfer.objects.create(
            user=self.user,
            from_account=self.main,
            to_account=to_account,
            amount=Decimal('10.00'),
            received_amount=Decimal('10.00'),
            date=timezone.localdate(),
        )

    def steps(self, name):
        response = self.client.get(reverse(name))
        self.assertEqual(response.status_code, 200)
        return response.context['steps'] if response.context else []

    # Bonus mission

    def test_final_step_offers_bonus(self):
        self.create_basics()
        (step,) = self.steps('dashboard')
        self.assertTrue(step['complete'])
        self.assertTrue(step['bonus'])
        self.assertIn('missão bônus', step['text'])
        self.assertContains(
            self.client.get(reverse('dashboard')), 'value="bonus"',
        )

    def test_no_bonus_offer_when_already_done(self):
        self.create_basics()
        self.create_transfer(self.create_savings())
        (step,) = self.steps('dashboard')
        self.assertTrue(step['complete'])
        self.assertFalse(step['bonus'])

    def test_bonus_action_starts_bonus_mission(self):
        self.create_basics()
        response = self.client.post(
            self.url, {'action': 'bonus', 'next': reverse('dashboard')},
        )
        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(self.profile().onboarding_bonus)
        self.assertFalse(self.profile().onboarding_completed)
        messages = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertEqual(messages, ['Missão bônus iniciada.'])

    def test_bonus_first_asks_for_second_account(self):
        self.create_basics()
        self.set_profile(onboarding_bonus=True)
        (step,) = self.steps('dashboard')
        self.assertEqual(step['target'], 'account-create')
        self.assertEqual(step['title'], 'Crie uma segunda conta')
        self.assertEqual(step['progress'], 'Missão bônus 1 de 2')
        (form,) = self.steps('account_create')
        self.assertEqual(form['mode'], 'dock')
        self.assertIn('Poupança', form['text'])

    def test_bonus_then_asks_for_transfer(self):
        self.create_basics()
        self.create_savings()
        self.set_profile(onboarding_bonus=True)
        (step,) = self.steps('account_list')
        self.assertEqual(step['target'], 'transfer-create')
        self.assertEqual(step['progress'], 'Missão bônus 2 de 2')
        self.assertEqual(step['link_url'], reverse('transfer_create'))
        (form,) = self.steps('transfer_create')
        self.assertEqual(form['mode'], 'dock')
        self.assertIn('valor recebido', form['text'])

    def test_bonus_done_points_to_accounts(self):
        self.create_basics()
        self.create_transfer(self.create_savings())
        self.set_profile(onboarding_bonus=True)
        (step,) = self.steps('dashboard')
        self.assertEqual(step['target'], 'accounts')
        self.assertEqual(step['title'], 'Missão bônus cumprida!')
        self.assertTrue(step['complete'])
        (dock,) = self.steps('transfer_list')
        self.assertEqual(dock['title'], 'Missão bônus cumprida!')
        self.assertEqual(dock['link_url'], reverse('dashboard'))

    def test_dashboard_marks_bonus_targets(self):
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'data-tour="transfer-create"')
        self.assertContains(response, 'data-tour="accounts"')

    def test_recap_includes_transfer_when_done(self):
        self.create_basics()
        self.create_transfer(self.create_savings())
        session = self.client.session
        session[RECAP_SESSION_KEY] = True
        session.save()
        targets = [step['target'] for step in self.steps('dashboard')]
        self.assertEqual(targets, [
            '', 'account-create', 'category-create', 'transaction-create',
            'transfer-create', 'balance',
        ])

    def test_bonus_counts_only_own_data(self):
        self.create_basics()
        other = create_user(email='joao@example.com')
        Account.objects.create(user=other, name='A', is_main=True)
        Account.objects.create(user=other, name='B')
        self.set_profile(onboarding_bonus=True)
        (step,) = self.steps('dashboard')
        self.assertEqual(step['target'], 'account-create')

    # Tips

    def test_new_user_has_all_tips_pending(self):
        self.assertEqual(self.profile().seen_tips, [])
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(
            response.wsgi_request.pending_tips, list(TIP_KEYS),
        )

    def test_no_tips_during_tutorial(self):
        steps = self.steps('dashboard')
        self.assertNotIn('tip', {step['mode'] for step in steps})

    def test_tips_by_page_after_tutorial(self):
        self.set_profile(onboarding_completed=True)
        expected = {
            'dashboard': ['hide_balances', 'preferences'],
            'account_list': ['hide_balances', 'main_account'],
            'transaction_list': ['transaction_filters'],
            'category_list': [],
        }
        for name, tips in expected.items():
            steps = self.steps(name)
            self.assertEqual([step['tip'] for step in steps], tips, name)
            for step in steps:
                self.assertEqual(step['mode'], 'tip')
                self.assertEqual(step['progress'], 'Dica')

    def test_pages_mark_tip_targets(self):
        self.set_profile(onboarding_completed=True)
        Account.objects.create(user=self.user, name='Nubank', is_main=True)
        targets = {
            'dashboard': ['balance-toggle', 'preferences'],
            'account_list': ['balance-toggle', 'main-account'],
            'transaction_list': ['transaction-filters'],
        }
        for name, names in targets.items():
            response = self.client.get(reverse(name))
            for target in names:
                self.assertContains(response, f'data-tour="{target}"')
        self.assertContains(
            self.client.get(reverse('transfer_list')),
            'data-tour="transfer-create"',
        )

    def test_tip_action_marks_tip_seen(self):
        self.set_profile(onboarding_completed=True)
        response = self.client.post(self.url, {
            'action': 'tip',
            'tip': 'hide_balances',
            'next': reverse('account_list'),
        })
        self.assertRedirects(response, reverse('account_list'))
        self.assertEqual(self.profile().seen_tips, ['hide_balances'])
        self.assertEqual(list(get_messages(response.wsgi_request)), [])
        steps = self.steps('account_list')
        self.assertEqual([step['tip'] for step in steps], ['main_account'])

    def test_tip_action_is_idempotent_and_rejects_unknown_tips(self):
        self.client.post(self.url, {'action': 'tip', 'tip': 'preferences'})
        self.client.post(self.url, {'action': 'tip', 'tip': 'preferences'})
        self.client.post(self.url, {'action': 'tip', 'tip': 'bogus'})
        self.assertEqual(self.profile().seen_tips, ['preferences'])

    def test_tips_off_marks_every_tip(self):
        self.set_profile(onboarding_completed=True)
        response = self.client.post(self.url, {'action': 'tips_off'})
        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(self.profile().seen_tips, list(TIP_KEYS))
        page = self.client.get(reverse('dashboard'))
        self.assertNotContains(page, 'onboarding-steps')

    def test_restart_resets_tips_and_bonus(self):
        self.set_profile(
            onboarding_completed=True,
            onboarding_bonus=True,
            seen_tips=list(TIP_KEYS),
        )
        self.client.post(self.url, {'action': 'restart'})
        profile = self.profile()
        self.assertFalse(profile.onboarding_completed)
        self.assertFalse(profile.onboarding_bonus)
        self.assertEqual(profile.seen_tips, [])

    def test_tip_actions_only_change_request_user(self):
        other = create_user(email='joao@example.com')
        self.client.post(self.url, {'action': 'tips_off'})
        self.client.post(self.url, {'action': 'bonus'})
        other.profile.refresh_from_db()
        self.assertEqual(other.profile.seen_tips, [])
        self.assertFalse(other.profile.onboarding_bonus)

    def test_tips_in_english(self):
        self.set_profile(onboarding_completed=True, language='en-gb')
        steps = self.steps('dashboard')
        self.assertEqual(steps[0]['title'], 'Hide balances')
        self.assertEqual(steps[0]['progress'], 'Tip')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Got it')
        self.assertContains(response, 'No more tips')
