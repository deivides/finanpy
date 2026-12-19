from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.forms import AccountForm
from accounts.models import Account, Currency
from categories.models import Category, CategoryType
from transactions.forms import TransactionForm
from transactions.models import Transaction, TransactionType

from .forms import (
    RECEIVED_AMOUNT_REQUIRED_MESSAGE,
    SAME_ACCOUNT_MESSAGE,
    TransferForm,
)
from .models import Transfer

User = get_user_model()
PASSWORD = 'Sup3r-Segura-2026!'


def create_user(email='maria@example.com'):
    # Terms accepted, or TermsAcceptanceMiddleware redirects (18.5.5).
    return User.objects.create_user(
        email=email, password=PASSWORD, terms_version=settings.TERMS_VERSION,
    )


def create_account(user, name, **extra):
    extra.setdefault('initial_balance', Decimal('0.00'))
    return Account.objects.create(user=user, name=name, **extra)


def create_transfer(user, source, target, amount, received=None, **extra):
    return Transfer.objects.create(
        user=user,
        from_account=source,
        to_account=target,
        amount=Decimal(amount),
        received_amount=Decimal(received or amount),
        **extra,
    )


def transfer_data(source, target, amount='100.00', **overrides):
    data = {
        'from_account': source.pk,
        'to_account': target.pk,
        'amount': amount,
        'received_amount': '',
        'date': timezone.localdate().isoformat(),
        'description': 'Reserva do aluguel',
    }
    data.update(overrides)
    return data


def message_texts(response):
    return [str(m) for m in get_messages(response.wsgi_request)]


class TransferBalanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.main = create_account(
            cls.user, 'Principal', is_main=True,
            initial_balance=Decimal('1000.00'), currency=Currency.EUR,
        )
        cls.savings = create_account(
            cls.user, 'Savings', currency=Currency.EUR,
        )
        cls.brl = create_account(cls.user, 'Nubank', currency=Currency.BRL)

    def test_transfer_moves_balance_between_accounts(self):
        create_transfer(self.user, self.main, self.savings, '300.00')
        create_transfer(self.user, self.savings, self.main, '50.00')
        self.assertEqual(self.main.balance, Decimal('750.00'))
        self.assertEqual(self.savings.balance, Decimal('250.00'))

    def test_cross_currency_uses_received_amount(self):
        create_transfer(self.user, self.main, self.brl, '100.00', '620.50')
        self.assertEqual(self.main.balance, Decimal('900.00'))
        self.assertEqual(self.brl.balance, Decimal('620.50'))

    def test_transfers_are_not_income_or_expense_on_dashboard(self):
        create_transfer(self.user, self.main, self.savings, '300.00')
        self.client.force_login(self.user)
        response = self.client.get(reverse('dashboard'))
        eur = next(
            row for row in response.context['currency_totals']
            if row['currency'] == Currency.EUR
        )
        self.assertEqual(eur['income'], Decimal('0'))
        self.assertEqual(eur['expense'], Decimal('0'))
        # The total balance of the currency does not change.
        self.assertEqual(eur['balance'], Decimal('1000.00'))


class TransferFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.other = create_user(email='joao@example.com')
        cls.main = create_account(cls.user, 'Principal', is_main=True)
        cls.savings = create_account(cls.user, 'Savings')
        cls.gbp = create_account(cls.user, 'Monzo', currency=Currency.GBP)
        cls.foreign = create_account(cls.other, 'Alheia', is_main=True)

    def form(self, data=None, **kwargs):
        return TransferForm(data, user=self.user, **kwargs)

    def test_only_user_accounts_are_offered(self):
        form = self.form()
        for name in ('from_account', 'to_account'):
            self.assertQuerySetEqual(
                form.fields[name].queryset,
                [self.main, self.gbp, self.savings],
                ordered=False,
            )

    def test_no_user_offers_no_accounts(self):
        form = TransferForm()
        self.assertFalse(form.fields['from_account'].queryset.exists())

    def test_source_defaults_to_main_account(self):
        self.assertEqual(self.form().initial['from_account'], self.main.pk)

    def test_foreign_account_is_rejected(self):
        form = self.form(transfer_data(self.main, self.foreign))
        self.assertFalse(form.is_valid())
        self.assertIn('to_account', form.errors)

    def test_same_account_is_rejected(self):
        form = self.form(transfer_data(self.main, self.main))
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['to_account'], [SAME_ACCOUNT_MESSAGE])

    def test_amount_must_be_positive(self):
        form = self.form(transfer_data(self.main, self.savings, '0'))
        self.assertFalse(form.is_valid())
        self.assertIn('amount', form.errors)

    def test_same_currency_receives_the_amount_sent(self):
        form = self.form(
            transfer_data(self.main, self.savings, received_amount='999')
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data['received_amount'], Decimal('100.00')
        )

    def test_cross_currency_requires_received_amount(self):
        form = self.form(transfer_data(self.main, self.gbp))
        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors['received_amount'],
            [RECEIVED_AMOUNT_REQUIRED_MESSAGE],
        )

    def test_cross_currency_keeps_received_amount(self):
        form = self.form(
            transfer_data(self.main, self.gbp, received_amount='15.30')
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data['received_amount'], Decimal('15.30')
        )


class TransferViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.other = create_user(email='joao@example.com')
        cls.main = create_account(cls.user, 'Principal', is_main=True)
        cls.savings = create_account(cls.user, 'Savings')
        cls.other_main = create_account(cls.other, 'Alheia', is_main=True)
        cls.other_savings = create_account(cls.other, 'Alheia 2')

    def setUp(self):
        self.client.force_login(self.user)

    def test_login_required(self):
        self.client.logout()
        for url in (
            reverse('transfer_list'),
            reverse('transfer_create'),
        ):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse('login'), response.url)

    def test_create_transfer(self):
        response = self.client.post(
            reverse('transfer_create'),
            transfer_data(self.main, self.savings),
        )
        self.assertRedirects(response, reverse('transfer_list'))
        transfer = Transfer.objects.get()
        self.assertEqual(transfer.user, self.user)
        self.assertEqual(transfer.received_amount, Decimal('100.00'))
        self.assertIn(
            'Transferência realizada com sucesso.', message_texts(response)
        )

    def test_create_prefills_source_from_query_string(self):
        response = self.client.get(
            reverse('transfer_create'), {'from_account': self.savings.pk}
        )
        self.assertEqual(
            response.context['form'].initial['from_account'],
            self.savings.pk,
        )

    def test_list_shows_only_own_transfers(self):
        mine = create_transfer(self.user, self.main, self.savings, '10')
        create_transfer(
            self.other, self.other_main, self.other_savings, '20'
        )
        response = self.client.get(reverse('transfer_list'))
        self.assertEqual(list(response.context['transfers']), [mine])

    def test_other_user_transfer_returns_404(self):
        theirs = create_transfer(
            self.other, self.other_main, self.other_savings, '20'
        )
        for name in ('transfer_update', 'transfer_delete'):
            response = self.client.get(reverse(name, args=[theirs.pk]))
            self.assertEqual(response.status_code, 404)

    def test_update_transfer(self):
        transfer = create_transfer(self.user, self.main, self.savings, '10')
        response = self.client.post(
            reverse('transfer_update', args=[transfer.pk]),
            transfer_data(self.main, self.savings, '25.00'),
        )
        self.assertRedirects(response, reverse('transfer_list'))
        transfer.refresh_from_db()
        self.assertEqual(transfer.amount, Decimal('25.00'))
        self.assertEqual(transfer.received_amount, Decimal('25.00'))

    def test_delete_transfer_restores_balances(self):
        transfer = create_transfer(self.user, self.main, self.savings, '10')
        response = self.client.post(
            reverse('transfer_delete', args=[transfer.pk])
        )
        self.assertRedirects(response, reverse('transfer_list'))
        self.assertFalse(Transfer.objects.exists())
        self.assertEqual(self.main.balance, Decimal('0.00'))
        self.assertIn(
            'Transferência excluída com sucesso.', message_texts(response)
        )

    def test_account_with_transfers_cannot_be_deleted(self):
        create_transfer(self.user, self.main, self.savings, '10')
        response = self.client.post(
            reverse('account_delete', args=[self.savings.pk])
        )
        self.assertRedirects(response, reverse('account_list'))
        self.assertTrue(Account.objects.filter(pk=self.savings.pk).exists())

    def test_deleting_user_deletes_transfers(self):
        create_transfer(self.user, self.main, self.savings, '10')
        self.user.delete()
        self.assertFalse(Transfer.objects.exists())


class MainAccountDefaultsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = create_user()
        cls.savings = create_account(cls.user, 'Savings')
        cls.main = create_account(cls.user, 'Principal', is_main=True)
        Category.objects.create(
            user=cls.user, name='Mercado',
            category_type=CategoryType.EXPENSE,
        )

    def test_new_transaction_defaults_to_main_account(self):
        form = TransactionForm(user=self.user)
        self.assertEqual(form.initial['account'], self.main.pk)

    def test_editing_transaction_keeps_its_account(self):
        transaction = Transaction.objects.create(
            user=self.user, account=self.savings,
            category=Category.objects.get(),
            description='Feira', amount=Decimal('5'),
            transaction_type=TransactionType.EXPENSE,
        )
        form = TransactionForm(instance=transaction, user=self.user)
        self.assertEqual(form.initial['account'], self.savings.pk)

    def test_currency_change_needs_confirmation_with_transfers(self):
        create_transfer(self.user, self.main, self.savings, '10')
        form = AccountForm(instance=self.savings, user=self.user)
        self.assertIn('confirm_currency_change', form.fields)
