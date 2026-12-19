import datetime
import re
from decimal import Decimal
from unittest import mock
from zoneinfo import ZoneInfo

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import RequestFactory, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.formats import date_format

from accounts.models import Account, AccountType, Currency
from categories.models import Category, CategoryType
from core import ratelimit
from core.forms import BLANK_CHOICE_LABEL, CHECKBOX_CLASS, StyledFormMixin
from core.views import month_label
from profiles.models import Profile
from transactions.models import Transaction
from transfers.models import Transfer

User = get_user_model()

PASSWORD = 'Sup3r-Segura-2026!'
NO_ACCOUNTS_MESSAGE = 'Você ainda não cadastrou nenhuma conta.'
NO_TRANSACTIONS_MESSAGE = 'Você ainda não registrou nenhuma transação.'
NO_CATEGORY_MESSAGE = (
    'Cadastre uma categoria para registrar sua primeira transação.'
)
NO_ACCOUNT_AND_CATEGORY_MESSAGE = (
    'Cadastre uma conta e uma categoria para registrar sua primeira '
    'transação.'
)


def create_user(email='maria@example.com', password=PASSWORD, **extra):
    extra.setdefault('first_name', 'Maria')
    extra.setdefault('last_name', 'Silva')
    # Terms accepted, or TermsAcceptanceMiddleware redirects (18.5.5).
    extra.setdefault('terms_version', settings.TERMS_VERSION)
    return User.objects.create_user(email=email, password=password, **extra)


def create_account(user, name='Nubank', **extra):
    extra.setdefault('initial_balance', Decimal('0.00'))
    return Account.objects.create(user=user, name=name, **extra)


def create_category(user, name='Salário', category_type=CategoryType.INCOME):
    return Category.objects.create(
        user=user, name=name, category_type=category_type,
    )


def create_transaction(account, category, amount=Decimal('100.00'), **extra):
    extra.setdefault('description', 'Lançamento')
    extra.setdefault('transaction_type', category.category_type)
    extra.setdefault('date', timezone.localdate())
    return Transaction.objects.create(
        user=account.user,
        account=account,
        category=category,
        amount=amount,
        **extra,
    )


def month_dates():
    """Dates around the current month, safe on month and year boundaries."""
    today = timezone.localdate()
    first_day = today.replace(day=1)
    next_month = (first_day + datetime.timedelta(days=32)).replace(day=1)
    return {
        'today': today,
        'first_day': first_day,
        'last_day': next_month - datetime.timedelta(days=1),
        'previous_month': first_day - datetime.timedelta(days=1),
        'next_month': next_month,
        'last_year': first_day.replace(year=first_day.year - 1),
    }


def single_currency_totals(context):
    """The only row of context['currency_totals'] (one-currency tests)."""
    (row,) = context['currency_totals']
    return row


class HomeViewTests(TestCase):
    """PRD 9.6.1: the public home is open to anonymous visitors."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('home')
        cls.user = create_user()

    def test_anonymous_get_returns_200_with_template(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')

    def test_anonymous_sees_signup_and_login_links(self):
        response = self.client.get(self.url)
        self.assertContains(
            response,
            f'<a href="{reverse("signup")}" class="btn-primary">'
            'Cadastre-se</a>',
            html=True,
        )
        self.assertContains(
            response,
            f'<a href="{reverse("login")}" class="btn-secondary">Entrar</a>',
            html=True,
        )
        self.assertNotContains(response, 'Ir para o dashboard')

    def test_authenticated_get_returns_200_without_redirect(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')

    def test_authenticated_sees_dashboard_link_instead_of_signup(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertContains(
            response,
            f'<a href="{reverse("dashboard")}" class="btn-primary">'
            'Ir para o dashboard</a>',
            html=True,
        )
        self.assertNotContains(response, 'Cadastre-se')
        self.assertNotContains(response, f'href="{reverse("signup")}"')
        self.assertNotContains(response, f'href="{reverse("login")}"')


class DashboardAccessTests(TestCase):
    """PRD 9.6.2: the dashboard requires login."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('dashboard')
        cls.user = create_user()

    def test_anonymous_get_redirects_to_login_with_next(self):
        response = self.client.get(self.url)
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
        )

    def test_anonymous_response_has_no_dashboard_content(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertTemplateNotUsed(response, 'dashboard.html')

    def test_authenticated_get_returns_200_with_template(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'dashboard.html')
        self.assertContains(response, 'Olá, Maria!')

    def test_login_redirects_back_to_dashboard(self):
        response = self.client.post(
            f'{reverse("login")}?next={self.url}',
            {'username': self.user.email, 'password': PASSWORD},
        )
        self.assertRedirects(response, self.url)


class DashboardTotalsTests(TestCase):
    """PRD 9.6.3: total balance and current month totals."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('dashboard')
        cls.user = create_user()
        cls.bank = create_account(
            cls.user, 'Nubank', bank_name='Nu Pagamentos',
            initial_balance=Decimal('1000.00'),
        )
        cls.wallet = create_account(
            cls.user, 'Carteira', account_type=AccountType.WALLET,
            initial_balance=Decimal('-50.00'),
        )
        salary = create_category(cls.user, 'Salário', CategoryType.INCOME)
        food = create_category(cls.user, 'Alimentação', CategoryType.EXPENSE)
        dates = month_dates()
        # Current month, including its first and last days.
        create_transaction(
            cls.bank, salary, Decimal('3000.00'), date=dates['first_day'],
        )
        create_transaction(
            cls.wallet, salary, Decimal('500.50'), date=dates['last_day'],
        )
        create_transaction(
            cls.bank, food, Decimal('1200.25'), date=dates['first_day'],
        )
        create_transaction(
            cls.wallet, food, Decimal('99.75'), date=dates['today'],
        )
        # Other months: they count for the balance, not for the month.
        create_transaction(
            cls.bank, salary, Decimal('700.00'), date=dates['previous_month'],
        )
        create_transaction(
            cls.bank, food, Decimal('40.00'), date=dates['previous_month'],
        )
        create_transaction(
            cls.bank, food, Decimal('60.00'), date=dates['next_month'],
        )
        # Same month of the previous year.
        create_transaction(
            cls.bank, salary, Decimal('900.00'), date=dates['last_year'],
        )
        create_transaction(
            cls.wallet, food, Decimal('10.00'), date=dates['last_year'],
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.response = self.client.get(self.url)

    def test_total_balance_sums_every_account_balance(self):
        # Nubank: 1000 + 3000 - 1200.25 + 700 - 40 - 60 + 900 = 4299.75
        # Carteira: -50 + 500.50 - 99.75 - 10 = 340.75
        total_balance = single_currency_totals(
            self.response.context
        )['balance']
        self.assertEqual(total_balance, Decimal('4640.50'))
        self.assertEqual(
            total_balance, self.bank.balance + self.wallet.balance,
        )
        self.assertIsInstance(total_balance, Decimal)

    def test_month_income_only_counts_current_month(self):
        month_income = single_currency_totals(self.response.context)['income']
        self.assertEqual(month_income, Decimal('3500.50'))
        self.assertIsInstance(month_income, Decimal)

    def test_month_expense_only_counts_current_month(self):
        month_expense = single_currency_totals(
            self.response.context
        )['expense']
        self.assertEqual(month_expense, Decimal('1300.00'))
        self.assertIsInstance(month_expense, Decimal)

    def test_month_result_is_income_minus_expense(self):
        self.assertEqual(
            single_currency_totals(self.response.context)['result'],
            Decimal('2200.50'),
        )

    def test_today_is_in_context(self):
        self.assertEqual(self.response.context['today'], timezone.localdate())

    def test_accounts_are_listed_by_name_with_current_balance(self):
        accounts = self.response.context['accounts']
        self.assertEqual(accounts, [self.wallet, self.bank])
        self.assertEqual(
            [account.current_balance for account in accounts],
            [Decimal('340.75'), Decimal('4299.75')],
        )

    def test_totals_are_rendered_in_brazilian_format(self):
        self.assertContains(self.response, 'R$ 4.640,50')
        self.assertContains(self.response, '+R$ 3.500,50')
        self.assertContains(self.response, '−R$ 1.300,00')
        self.assertContains(self.response, '+R$ 2.200,50')

    def test_accounts_are_rendered_with_balance(self):
        self.assertContains(self.response, 'Nu Pagamentos')
        self.assertContains(self.response, 'R$ 4.299,75')
        self.assertContains(self.response, 'R$ 340,75')
        self.assertContains(self.response, 'Gerenciar contas')
        self.assertNotContains(self.response, NO_ACCOUNTS_MESSAGE)


class DashboardNegativeResultTests(TestCase):
    """PRD 9.6.3: expenses above income give negative values."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        account = create_account(cls.user, initial_balance=Decimal('100.00'))
        salary = create_category(cls.user, 'Salário', CategoryType.INCOME)
        food = create_category(cls.user, 'Alimentação', CategoryType.EXPENSE)
        create_transaction(account, salary, Decimal('200.00'))
        create_transaction(account, food, Decimal('550.40'))

    def setUp(self):
        self.client.force_login(self.user)
        self.response = self.client.get(reverse('dashboard'))

    def test_month_result_is_negative(self):
        context = self.response.context
        self.assertEqual(
            single_currency_totals(context)['income'],
            Decimal('200.00'),
        )
        self.assertEqual(
            single_currency_totals(context)['expense'],
            Decimal('550.40'),
        )
        self.assertEqual(
            single_currency_totals(context)['result'],
            Decimal('-350.40'),
        )

    def test_total_balance_is_negative(self):
        self.assertEqual(
            single_currency_totals(self.response.context)['balance'],
            Decimal('-250.40'),
        )

    def test_negative_values_are_rendered_with_minus_sign(self):
        self.assertContains(self.response, '−R$ 350,40')
        self.assertContains(self.response, '−R$ 250,40')
        self.assertNotContains(self.response, '-350')
        self.assertNotContains(self.response, '-250')


class DashboardRecentTransactionsTests(TestCase):
    """PRD 9.6.3: the dashboard shows the 5 latest transactions."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        account = create_account(cls.user)
        food = create_category(cls.user, 'Alimentação', CategoryType.EXPENSE)
        today = timezone.localdate()
        # Created from the oldest to the newest, so the expected order is
        # not the insertion order.
        cls.transactions = [
            create_transaction(
                account, food, Decimal('10.00'),
                description=f'Compra de {days} dias atrás',
                date=today - datetime.timedelta(days=days),
            )
            for days in range(6, -1, -1)
        ]
        cls.transactions.reverse()

    def setUp(self):
        self.client.force_login(self.user)
        self.response = self.client.get(reverse('dashboard'))

    def test_lists_only_five_transactions_newest_first(self):
        self.assertQuerySetEqual(
            self.response.context['recent_transactions'],
            self.transactions[:5],
        )

    def test_older_transactions_are_not_rendered(self):
        self.assertContains(self.response, 'Compra de 0 dias atrás')
        self.assertContains(self.response, 'Compra de 4 dias atrás')
        self.assertNotContains(self.response, 'Compra de 5 dias atrás')
        self.assertNotContains(self.response, 'Compra de 6 dias atrás')

    def test_renders_link_to_all_transactions(self):
        self.assertContains(self.response, 'Ver todas as transações')
        self.assertNotContains(self.response, NO_TRANSACTIONS_MESSAGE)


class DashboardEmptyStateTests(TestCase):
    """PRD 9.6.3: a user without data sees zeros and the empty states."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('dashboard')
        cls.user = create_user()

    def setUp(self):
        self.client.force_login(self.user)

    def test_totals_are_decimal_zero(self):
        response = self.client.get(self.url)
        # Without accounts there is one row, in the default currency (BRL).
        totals = single_currency_totals(response.context)
        self.assertEqual(totals['currency'], Currency.BRL)
        for key in ('balance', 'income', 'expense', 'result'):
            with self.subTest(key=key):
                self.assertEqual(totals[key], Decimal('0'))
                self.assertIsInstance(totals[key], Decimal)

    def test_lists_are_empty(self):
        response = self.client.get(self.url)
        self.assertEqual(response.context['accounts'], [])
        self.assertQuerySetEqual(response.context['recent_transactions'], [])

    def test_zero_values_are_rendered_without_sign(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'R$ 0,00', count=4)
        self.assertNotContains(response, '+R$')
        self.assertNotContains(response, '−R$')

    def test_empty_states_without_accounts(self):
        response = self.client.get(self.url)
        self.assertContains(response, NO_ACCOUNTS_MESSAGE)
        self.assertContains(response, NO_ACCOUNT_AND_CATEGORY_MESSAGE)
        self.assertNotContains(response, 'Gerenciar contas')
        self.assertNotContains(response, 'Ver todas as transações')

    def test_empty_state_with_account_and_no_category(self):
        create_account(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, NO_CATEGORY_MESSAGE)
        self.assertNotContains(response, NO_ACCOUNTS_MESSAGE)

    def test_empty_state_with_account_and_category(self):
        create_account(self.user, initial_balance=Decimal('75.00'))
        create_category(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, NO_TRANSACTIONS_MESSAGE)
        self.assertEqual(
            single_currency_totals(response.context)['balance'],
            Decimal('75.00'),
        )
        self.assertEqual(
            single_currency_totals(response.context)['income'],
            Decimal('0'),
        )


class DashboardIsolationTests(TestCase):
    """PRD 9.6.3: the dashboard only uses the logged-in user's data."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('dashboard')
        cls.user = create_user()
        cls.other_user = create_user(
            email='joao@example.com', first_name='João',
        )
        cls.newcomer = create_user(email='ana@example.com', first_name='Ana')
        cls.account = create_account(
            cls.user, 'Conta da Maria', initial_balance=Decimal('100.00'),
        )
        salary = create_category(cls.user, 'Salário', CategoryType.INCOME)
        food = create_category(cls.user, 'Alimentação', CategoryType.EXPENSE)
        cls.income = create_transaction(
            cls.account, salary, Decimal('1000.00'),
            description='Salário da Maria',
        )
        cls.expense = create_transaction(
            cls.account, food, Decimal('150.00'),
            description='Mercado da Maria',
        )
        cls.foreign_account = create_account(
            cls.other_user, 'Conta Secreta do João',
            bank_name='Banco Estrangeiro',
            initial_balance=Decimal('9999.00'),
        )
        foreign_salary = create_category(
            cls.other_user, 'Renda do João', CategoryType.INCOME,
        )
        foreign_food = create_category(
            cls.other_user, 'Gasto do João', CategoryType.EXPENSE,
        )
        cls.foreign_income = create_transaction(
            cls.foreign_account, foreign_salary, Decimal('7777.00'),
            description='Receita Secreta do João',
        )
        cls.foreign_expense = create_transaction(
            cls.foreign_account, foreign_food, Decimal('333.00'),
            description='Despesa Secreta do João',
        )

    def test_totals_only_count_own_data(self):
        self.client.force_login(self.user)
        context = self.client.get(self.url).context
        self.assertEqual(
            single_currency_totals(context)['balance'],
            Decimal('950.00'),
        )
        self.assertEqual(
            single_currency_totals(context)['income'],
            Decimal('1000.00'),
        )
        self.assertEqual(
            single_currency_totals(context)['expense'],
            Decimal('150.00'),
        )
        self.assertEqual(
            single_currency_totals(context)['result'],
            Decimal('850.00'),
        )

    def test_lists_only_have_own_data(self):
        self.client.force_login(self.user)
        context = self.client.get(self.url).context
        self.assertEqual(context['accounts'], [self.account])
        self.assertQuerySetEqual(
            context['recent_transactions'], [self.income, self.expense],
            ordered=False,
        )

    def test_other_users_data_is_not_rendered(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, 'Conta da Maria')
        self.assertContains(response, 'Salário da Maria')
        for text in (
            'Conta Secreta do João', 'Banco Estrangeiro',
            'Receita Secreta do João', 'Despesa Secreta do João',
            'Renda do João', 'Gasto do João', '7.777,00', '333,00',
        ):
            with self.subTest(text=text):
                self.assertNotContains(response, text)

    def test_other_user_sees_only_own_data(self):
        self.client.force_login(self.other_user)
        response = self.client.get(self.url)
        context = response.context
        self.assertEqual(context['accounts'], [self.foreign_account])
        self.assertEqual(
            single_currency_totals(context)['balance'],
            Decimal('17443.00'),
        )
        self.assertEqual(
            single_currency_totals(context)['income'],
            Decimal('7777.00'),
        )
        self.assertEqual(
            single_currency_totals(context)['expense'],
            Decimal('333.00'),
        )
        self.assertQuerySetEqual(
            context['recent_transactions'],
            [self.foreign_income, self.foreign_expense],
            ordered=False,
        )
        self.assertNotContains(response, 'Conta da Maria')
        self.assertNotContains(response, 'Salário da Maria')

    def test_user_without_data_sees_zeros_despite_other_users_data(self):
        self.client.force_login(self.newcomer)
        response = self.client.get(self.url)
        context = response.context
        self.assertEqual(context['accounts'], [])
        self.assertQuerySetEqual(context['recent_transactions'], [])
        self.assertEqual(
            single_currency_totals(context)['balance'],
            Decimal('0'),
        )
        self.assertEqual(
            single_currency_totals(context)['income'],
            Decimal('0'),
        )
        self.assertEqual(
            single_currency_totals(context)['expense'],
            Decimal('0'),
        )
        self.assertEqual(
            single_currency_totals(context)['result'],
            Decimal('0'),
        )
        self.assertContains(response, NO_ACCOUNTS_MESSAGE)
        self.assertNotContains(response, 'Conta da Maria')
        self.assertNotContains(response, 'Conta Secreta do João')


class StyledFormMixinTests(SimpleTestCase):
    """StyledFormMixin applies the design system classes (PRD 9.6)."""

    class SampleForm(StyledFormMixin, forms.Form):
        name = forms.CharField(
            widget=forms.TextInput(attrs={'class': 'w-full form-input'}),
        )
        is_active = forms.BooleanField(required=False)
        due_date = forms.DateField()
        custom_date = forms.DateField(
            widget=forms.DateInput(format='%d/%m/%Y'),
        )
        kind = forms.ChoiceField(
            choices=[('', '---------'), ('a', 'Opção A')], required=False,
        )
        fixed_kind = forms.ChoiceField(choices=[('a', 'Opção A')])

    def setUp(self):
        self.form = self.SampleForm()

    def widget_classes(self, name):
        return self.form.fields[name].widget.attrs['class'].split()

    def test_checkbox_gets_checkbox_class_instead_of_input_class(self):
        self.assertEqual(
            self.widget_classes('is_active'), CHECKBOX_CLASS.split(),
        )

    def test_existing_classes_are_kept_and_not_duplicated(self):
        self.assertEqual(self.widget_classes('name'), ['w-full', 'form-input'])

    def test_date_input_without_format_renders_as_html5_iso_date(self):
        widget = self.form.fields['due_date'].widget
        self.assertEqual(widget.input_type, 'date')
        self.assertEqual(
            widget.format_value(datetime.date(2026, 3, 5)), '2026-03-05',
        )

    def test_date_input_keeps_explicit_format(self):
        widget = self.form.fields['custom_date'].widget
        self.assertEqual(widget.input_type, 'date')
        self.assertEqual(widget.format, '%d/%m/%Y')

    def test_blank_choice_label_is_translated(self):
        self.assertEqual(
            list(self.form.fields['kind'].choices),
            [('', BLANK_CHOICE_LABEL), ('a', 'Opção A')],
        )

    def test_choices_without_blank_option_are_untouched(self):
        self.assertEqual(
            list(self.form.fields['fixed_kind'].choices), [('a', 'Opção A')],
        )


class DashboardMultiCurrencyTests(TestCase):
    """Totals per currency: amounts of different currencies never mix."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('dashboard')
        cls.user = create_user()
        # Declared EUR first: the rows still follow Currency order (BRL).
        cls.aib = create_account(
            cls.user,
            name='AIB',
            currency=Currency.EUR,
            initial_balance=Decimal('1000.00'),
        )
        cls.nubank = create_account(
            cls.user, name='Nubank', initial_balance=Decimal('500.00'),
        )
        salary = create_category(cls.user)
        market = create_category(
            cls.user, name='Mercado', category_type=CategoryType.EXPENSE,
        )
        create_transaction(cls.aib, salary, Decimal('3500.00'))
        create_transaction(cls.aib, market, Decimal('180.40'))
        create_transaction(cls.nubank, market, Decimal('640.00'))
        # Last month: counts in the balance, not in the month totals.
        create_transaction(
            cls.nubank,
            salary,
            Decimal('100.00'),
            date=month_dates()['previous_month'],
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.response = self.client.get(self.url)

    def test_one_row_per_currency_in_currency_order(self):
        rows = self.response.context['currency_totals']
        self.assertEqual(
            [row['currency'] for row in rows],
            [Currency.BRL, Currency.EUR],
        )

    def test_totals_are_computed_per_currency(self):
        brl, eur = self.response.context['currency_totals']
        self.assertEqual(brl['balance'], Decimal('-40.00'))
        self.assertEqual(brl['income'], Decimal('0'))
        self.assertEqual(brl['expense'], Decimal('640.00'))
        self.assertEqual(brl['result'], Decimal('-640.00'))
        self.assertEqual(eur['balance'], Decimal('4319.60'))
        self.assertEqual(eur['income'], Decimal('3500.00'))
        self.assertEqual(eur['expense'], Decimal('180.40'))
        self.assertEqual(eur['result'], Decimal('3319.60'))

    def test_values_render_with_their_currency(self):
        self.assertContains(self.response, '\u2212R$ 40,00')
        self.assertContains(self.response, '€ 4.319,60', count=2)
        self.assertContains(self.response, '+€ 3.500,00', count=2)
        self.assertContains(self.response, '\u2212€ 180,40', count=2)
        self.assertContains(self.response, '+€ 3.319,60')
        self.assertContains(self.response, '\u2212R$ 640,00', count=3)

    def test_currencies_without_accounts_are_not_shown(self):
        self.assertNotContains(self.response, 'US$')
        self.assertNotContains(self.response, '£')

    def test_hidden_values_keep_currency_symbols(self):
        self.client.post(reverse('toggle_balances'))
        response = self.client.get(self.url)
        # Total balance, result, income and expense per currency plus
        # the two account balances.
        self.assertContains(response, 'R$ ••••••', count=5)
        self.assertContains(response, '€ ••••••', count=5)
        self.assertNotContains(response, '4.319,60')


class UserPreferencesMiddlewareTests(TestCase):
    """Language and time zone (PRD RF38, RF40, RF41, RF42)."""

    @classmethod
    def setUpTestData(cls):
        cls.home_url = reverse('home')
        cls.dashboard_url = reverse('dashboard')
        cls.user = create_user()

    def set_profile(self, **fields):
        Profile.objects.filter(user=self.user).update(**fields)

    def html_lang(self, response):
        return re.search(r'<html lang="([^"]+)"', response.content.decode())[1]

    def test_visitor_without_preference_gets_portuguese(self):
        response = self.client.get(self.home_url)
        self.assertEqual(self.html_lang(response), 'pt-br')

    def test_visitor_follows_accept_language(self):
        for header in ('en-GB', 'en-US,en;q=0.9', 'en'):
            with self.subTest(header=header):
                response = self.client.get(
                    self.home_url, HTTP_ACCEPT_LANGUAGE=header,
                )
                self.assertEqual(self.html_lang(response), 'en-gb')
                self.assertEqual(response['Content-Language'], 'en-gb')

    def test_visitor_with_unsupported_language_gets_portuguese(self):
        response = self.client.get(self.home_url, HTTP_ACCEPT_LANGUAGE='de')
        self.assertEqual(self.html_lang(response), 'pt-br')

    def test_visitor_language_cookie_wins_over_accept_language(self):
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'en-gb'
        response = self.client.get(self.home_url, HTTP_ACCEPT_LANGUAGE='pt')
        self.assertEqual(self.html_lang(response), 'en-gb')

    def test_profile_language_wins_over_browser_and_cookie(self):
        self.set_profile(language='en-gb')
        self.client.force_login(self.user)
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'pt-br'
        response = self.client.get(
            self.dashboard_url, HTTP_ACCEPT_LANGUAGE='pt-BR',
        )
        self.assertEqual(self.html_lang(response), 'en-gb')

        self.set_profile(language='pt-br')
        response = self.client.get(
            self.dashboard_url, HTTP_ACCEPT_LANGUAGE='en',
        )
        self.assertEqual(self.html_lang(response), 'pt-br')

    def test_user_without_profile_follows_browser(self):
        Profile.objects.filter(user=self.user).delete()
        self.client.force_login(self.user)
        response = self.client.get(
            self.dashboard_url, HTTP_ACCEPT_LANGUAGE='en',
        )
        self.assertEqual(self.html_lang(response), 'en-gb')
        self.assertEqual(
            response.context['today'],
            timezone.localdate(timezone=ZoneInfo(settings.TIME_ZONE)),
        )

    def test_numbers_and_month_follow_the_language(self):
        create_account(
            self.user,
            name='AIB',
            currency=Currency.EUR,
            initial_balance=Decimal('1234.56'),
        )
        self.client.force_login(self.user)
        month = month_dates()['today']

        response = self.client.get(self.dashboard_url)
        self.assertContains(response, '€ 1.234,56')
        with translation.override('pt-br'):
            self.assertContains(
                response, date_format(month, 'YEAR_MONTH_FORMAT').lower(),
            )

        self.set_profile(language='en-gb')
        response = self.client.get(self.dashboard_url)
        self.assertContains(response, '€ 1,234.56')
        self.assertNotContains(response, '1.234,56')
        with translation.override('en-gb'):
            self.assertContains(
                response, date_format(month, 'YEAR_MONTH_FORMAT'),
            )

    def test_dates_are_day_first_in_both_languages(self):
        account = create_account(self.user)
        category = create_category(self.user)
        create_transaction(
            account, category, date=datetime.date(2026, 1, 5),
        )
        self.client.force_login(self.user)
        url = reverse('transaction_list')
        for language in ('pt-br', 'en-gb'):
            with self.subTest(language=language):
                self.set_profile(language=language)
                response = self.client.get(url)
                self.assertContains(response, '05/01/2026')
                self.assertNotContains(response, '01/05/2026')

    def test_time_zone_defines_today_and_current_month(self):
        account = create_account(self.user)
        category = create_category(self.user)
        create_transaction(
            account,
            category,
            Decimal('10.00'),
            date=datetime.date(2026, 12, 1),
        )
        # 30/11 12:00 UTC: still 30/11 in Sao Paulo, already 01/12 in
        # Auckland.
        instant = datetime.datetime(
            2026, 11, 30, 12, 0, tzinfo=datetime.timezone.utc,
        )
        self.client.force_login(self.user)
        with mock.patch('django.utils.timezone.now', return_value=instant):
            response = self.client.get(self.dashboard_url)
            self.assertEqual(
                response.context['today'], datetime.date(2026, 11, 30),
            )
            totals = single_currency_totals(response.context)
            self.assertEqual(totals['income'], Decimal('0'))

            self.set_profile(timezone='Pacific/Auckland')
            response = self.client.get(self.dashboard_url)
            self.assertEqual(
                response.context['today'], datetime.date(2026, 12, 1),
            )
            totals = single_currency_totals(response.context)
            self.assertEqual(totals['income'], Decimal('10.00'))

            # The new transaction form starts on the user's "today".
            response = self.client.get(reverse('transaction_create'))
            self.assertContains(response, 'value="2026-12-01"')

    def test_preferences_do_not_leak_after_the_response(self):
        self.set_profile(language='en-gb', timezone='Pacific/Auckland')
        self.client.force_login(self.user)
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response['Content-Language'], 'en-gb')
        self.assertEqual(translation.get_language(), settings.LANGUAGE_CODE)
        self.assertEqual(
            timezone.get_current_timezone_name(), settings.TIME_ZONE,
        )

    def test_unknown_time_zone_falls_back_to_default(self):
        self.set_profile(timezone='Mars/Olympus_Mons')
        self.client.force_login(self.user)
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['today'],
            timezone.localdate(timezone=ZoneInfo(settings.TIME_ZONE)),
        )


class MonthLabelTests(SimpleTestCase):
    def test_month_label_per_language(self):
        day = datetime.date(2026, 12, 2)
        with translation.override('pt-br'):
            self.assertEqual(month_label(day), 'dezembro de 2026')
        with translation.override('en-gb'):
            self.assertEqual(month_label(day), 'December 2026')


# Portuguese marks that must not appear in an English page: accented
# letters and common words of the interface.
PORTUGUESE_PATTERN = re.compile(
    r'[ãõçáéíóúâêôà]|\b(?:de|da|do|uma|conta|contas|saldo|nova|novo|'
    r'excluir|editar|salvar|cancelar|entrar|sair|entradas|saídas)\b',
    re.IGNORECASE,
)


def visible_text(html):
    """Visible text plus the accessible attributes of a page, without the
    language switcher's Portuguese option and the IANA time zone names
    (such as 'Africa/Porto-Novo').
    """
    html = re.sub(r'<(script|style)\b.*?</\1>', ' ', html, flags=re.S)
    html = re.sub(
        r'<select name="timezone".*?</select>', ' ', html, flags=re.S,
    )
    html = html.replace('Português (Brasil)', ' ')
    attributes = re.findall(
        r'(?:aria-label|title|placeholder|alt)="([^"]*)"', html,
    )
    text = re.sub(r'<[^>]+>', ' ', html)
    return ' '.join([text, *attributes])


class EnglishPagesTests(TestCase):
    """Main pages in en-gb (PRD RF38, RF39, RF43; task 12.8.3)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = create_user(first_name='Mary')
        Profile.objects.filter(user=cls.user).update(language='en-gb')
        cls.account = create_account(
            cls.user,
            name='AIB',
            currency=Currency.EUR,
            initial_balance=Decimal('1234.56'),
        )
        cls.category = create_category(cls.user, name='Salary')
        cls.transaction = create_transaction(
            cls.account,
            cls.category,
            description='Payslip',
            date=datetime.date(2026, 1, 5),
        )

    def assertEnglish(self, response):
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('<html lang="en-gb"', content)
        found = PORTUGUESE_PATTERN.findall(visible_text(content))
        self.assertEqual(found, [], response.request['PATH_INFO'])

    def test_public_pages_in_english(self):
        for name in ('home', 'login', 'signup'):
            with self.subTest(page=name):
                response = self.client.get(
                    reverse(name), HTTP_ACCEPT_LANGUAGE='en-GB',
                )
                self.assertEnglish(response)

    def test_app_pages_in_english(self):
        self.client.force_login(self.user)
        urls = [
            reverse('dashboard'),
            reverse('profile'),
            reverse('account_list'),
            reverse('account_create'),
            reverse('account_update', args=[self.account.pk]),
            reverse('account_delete', args=[self.account.pk]),
            reverse('category_list'),
            reverse('category_create'),
            reverse('category_update', args=[self.category.pk]),
            reverse('category_delete', args=[self.category.pk]),
            reverse('transaction_list'),
            reverse('transaction_create'),
            reverse('transaction_update', args=[self.transaction.pk]),
            reverse('transaction_delete', args=[self.transaction.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEnglish(self.client.get(url))

    def test_transfer_pages_in_english(self):
        # A second account in another currency, so the cross-currency
        # received amount is rendered too.
        monzo = create_account(self.user, name='Monzo', currency=Currency.GBP)
        transfer = Transfer.objects.create(
            user=self.user,
            from_account=self.account,
            to_account=monzo,
            amount=Decimal('100.00'),
            received_amount=Decimal('85.40'),
            description='Rent',
            date=datetime.date(2026, 1, 6),
        )
        self.client.force_login(self.user)
        urls = [
            reverse('transfer_list'),
            reverse('transfer_create'),
            reverse('transfer_update', args=[transfer.pk]),
            reverse('transfer_delete', args=[transfer.pk]),
            # Not the main account: the regular delete warning.
            reverse('account_delete', args=[monzo.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEnglish(self.client.get(url))

    def test_key_texts_dates_and_numbers(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Hello, Mary!')
        self.assertContains(response, 'Total balance')
        self.assertContains(response, 'Latest transactions')
        self.assertContains(response, '€ 1,334.56')
        self.assertContains(response, '05/01/2026')

        response = self.client.get(reverse('transaction_list'))
        self.assertContains(response, 'New transaction')
        self.assertContains(response, '+€ 100.00')
        self.assertContains(response, '05/01/2026')

    def test_messages_and_errors_in_english(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('account_create'),
            {
                'name': 'Revolut',
                'bank_name': '',
                'account_type': AccountType.CHECKING,
                'currency': Currency.EUR,
                'initial_balance': '0',
            },
            follow=True,
        )
        self.assertContains(response, 'Account created successfully.')

        response = self.client.post(reverse('account_create'), {})
        self.assertContains(response, 'This field is required.')

    def test_portuguese_profile_keeps_portuguese(self):
        Profile.objects.filter(user=self.user).update(language='pt-br')
        self.client.force_login(self.user)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Olá, Mary!')
        self.assertContains(response, 'Saldo total')
        self.assertContains(response, '€ 1.334,56')


# Sprint 18: attempt limits, legal pages and new pages in en-gb.


class RateLimitTests(TestCase):
    """18.1.2: counters per key and window in the cache (RNF28)."""

    def setUp(self):
        cache.clear()

    def test_cache_is_the_database_cache_table(self):
        self.assertEqual(
            settings.CACHES['default']['BACKEND'],
            'django.core.cache.backends.db.DatabaseCache',
        )
        self.assertEqual(
            settings.CACHES['default']['LOCATION'], 'finanpy_cache',
        )
        self.assertIn('finanpy_cache', connection.introspection.table_names())
        cache.set('ping', 'pong')
        self.assertEqual(cache.get('ping'), 'pong')

    def test_allow_counts_until_the_limit_within_the_window(self):
        self.assertTrue(ratelimit.allow('scope', 'key', 2, 60))
        self.assertTrue(ratelimit.allow('scope', 'key', 2, 60))
        self.assertFalse(ratelimit.allow('scope', 'key', 2, 60))
        self.assertTrue(ratelimit.allow('scope', 'other', 2, 60))
        self.assertTrue(ratelimit.allow('other-scope', 'key', 2, 60))
        now = ratelimit._now()
        with mock.patch('core.ratelimit._now', return_value=now + 61):
            self.assertTrue(ratelimit.allow('scope', 'key', 2, 60))

    def test_reaching_the_limit_restarts_the_window(self):
        now = ratelimit._now()
        ratelimit.hit('scope', 'key', 60, limit=2)
        with mock.patch('core.ratelimit._now', return_value=now + 50):
            ratelimit.hit('scope', 'key', 60, limit=2)
        with mock.patch('core.ratelimit._now', return_value=now + 100):
            self.assertTrue(ratelimit.is_limited('scope', 'key', 2))
        with mock.patch('core.ratelimit._now', return_value=now + 111):
            self.assertFalse(ratelimit.is_limited('scope', 'key', 2))

    def test_reset_clears_the_counter(self):
        ratelimit.hit('scope', 'key', 60)
        ratelimit.reset('scope', 'key')
        self.assertEqual(ratelimit.count('scope', 'key'), 0)

    def test_client_ip_ignores_forwarded_for_without_proxy(self):
        request = RequestFactory().get(
            '/', REMOTE_ADDR='10.0.0.1',
            HTTP_X_FORWARDED_FOR='203.0.113.9, 198.51.100.2',
        )
        self.assertEqual(ratelimit.client_ip(request), '10.0.0.1')

    def test_client_ip_uses_last_forwarded_for_behind_proxy(self):
        request = RequestFactory().get(
            '/', REMOTE_ADDR='172.18.0.3',
            HTTP_X_FORWARDED_FOR='203.0.113.9, 198.51.100.2',
        )
        with self.settings(BEHIND_PROXY=True):
            self.assertEqual(ratelimit.client_ip(request), '198.51.100.2')
            request.META.pop('HTTP_X_FORWARDED_FOR')
            self.assertEqual(ratelimit.client_ip(request), '172.18.0.3')

    def test_behind_proxy_defaults_to_false(self):
        self.assertFalse(settings.BEHIND_PROXY)


class LegalPagesTests(TestCase):
    """18.5.1-18.5.2: public terms and privacy pages and footer (RF83)."""

    def test_pages_are_public_with_date_and_contact(self):
        for name in ('terms', 'privacy'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'Última atualização:')
                self.assertContains(response, 'ezembro de 2026')
                self.assertContains(
                    response, f'mailto:{settings.CONTACT_EMAIL}',
                )
                self.assertNotContains(response, 'class="btn-primary')

    def test_privacy_has_the_minimum_content(self):
        response = self.client.get(reverse('privacy'))
        for text in (
            'Dados coletados', 'endereço IP', 'base legal',
            'provedor de envio de e-mails', '7 dias', 'Exportar meus dados',
            'Excluir minha conta',
        ):
            with self.subTest(text=text):
                self.assertContains(response, text)

    def test_public_footer_on_public_pages(self):
        for name in (
            'home', 'login', 'signup', 'password_reset',
            'password_reset_done', 'terms', 'privacy',
        ):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'data-public-footer')
                self.assertContains(response, f'href="{reverse("terms")}"')
                self.assertContains(response, f'href="{reverse("privacy")}"')

    def test_legal_pages_in_english(self):
        for name, title in (
            ('terms', 'Terms of use'), ('privacy', 'Privacy policy'),
        ):
            with self.subTest(page=name):
                response = self.client.get(
                    reverse(name), HTTP_ACCEPT_LANGUAGE='en-GB',
                )
                self.assertContains(response, title)
                self.assertContains(response, 'Last updated:')
                content = response.content.decode()
                self.assertIn('<html lang="en-gb"', content)
                # 'do' is also an English word ("do not") in the long texts.
                found = [
                    word
                    for word in PORTUGUESE_PATTERN.findall(
                        visible_text(content),
                    )
                    if word.lower() != 'do'
                ]
                self.assertEqual(found, [], name)


class SecurityPagesEnglishTests(TestCase):
    """18.7.1: the new pages are translated to en-gb."""

    def assertEnglish(self, response):
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('<html lang="en-gb"', content)
        found = PORTUGUESE_PATTERN.findall(visible_text(content))
        self.assertEqual(found, [], response.request['PATH_INFO'])

    def test_public_pages_in_english(self):
        urls = [
            reverse('password_reset'),
            reverse('password_reset_done'),
            reverse(
                'password_reset_confirm',
                kwargs={'uidb64': 'xx', 'token': 'abc-def'},
            ),
            reverse('email_change_confirm', args=['abc']),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEnglish(
                    self.client.get(url, HTTP_ACCEPT_LANGUAGE='en-GB'),
                )

    def test_app_pages_in_english(self):
        user = create_user(first_name='Mary', pending_email='new@example.com')
        Profile.objects.filter(user=user).update(language='en-gb')
        self.client.force_login(user)
        for name in ('profile', 'password_change', 'email_change',
                     'user_delete'):
            with self.subTest(page=name):
                self.assertEnglish(self.client.get(reverse(name)))

    def test_terms_accept_page_in_english(self):
        user = create_user(terms_version='')
        Profile.objects.filter(user=user).update(language='en-gb')
        self.client.force_login(user)
        response = self.client.get(reverse('terms_accept'))
        self.assertContains(response, 'We have updated our terms')
        self.assertEnglish(response)
