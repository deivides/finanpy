from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import models
from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils.translation import gettext_lazy as _

from transactions.models import TransactionType

CENT = Decimal('0.01')


class AccountType(models.TextChoices):
    CHECKING = 'checking', _('Conta corrente')
    SAVINGS = 'savings', _('Poupança')
    WALLET = 'wallet', _('Carteira')
    INVESTMENT = 'investment', _('Investimento')


class Currency(models.TextChoices):
    """ISO 4217 codes. The declaration order is the display order."""

    BRL = 'BRL', _('Real brasileiro (R$)')
    EUR = 'EUR', _('Euro (€)')
    USD = 'USD', _('Dólar americano (US$)')
    GBP = 'GBP', _('Libra esterlina (£)')


CURRENCY_SYMBOLS = {
    Currency.BRL: 'R$',
    Currency.EUR: '€',
    Currency.USD: 'US$',
    Currency.GBP: '£',
}


class Account(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='accounts',
        verbose_name=_('usuário'),
    )
    name = models.CharField(_('nome'), max_length=100)
    bank_name = models.CharField(_('banco'), max_length=100, blank=True)
    account_type = models.CharField(
        _('tipo'),
        max_length=20,
        choices=AccountType.choices,
        default=AccountType.CHECKING,
    )
    # Every amount of the account (initial balance, balance, transactions)
    # is in this currency. Amounts of different currencies are never summed.
    currency = models.CharField(
        _('moeda'),
        max_length=3,
        choices=Currency.choices,
        default=Currency.BRL,
    )
    initial_balance = models.DecimalField(
        _('saldo inicial'),
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
    )
    # The default account for expenses and the source of transfers. Each
    # user has at most one (constraint below); the first account created
    # becomes the main one (see AccountForm).
    is_main = models.BooleanField(_('conta principal'), default=False)
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    class Meta:
        ordering = ['-is_main', 'name']
        verbose_name = _('conta')
        verbose_name_plural = _('contas')
        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(is_main=True),
                name='unique_main_account_per_user',
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def balance(self):
        """Current balance: initial balance + income - expenses
        - transfers sent + transfers received.
        """
        money = DecimalField(max_digits=12, decimal_places=2)
        zero = Value(Decimal('0'), output_field=money)
        totals = self.transactions.aggregate(
            income=Coalesce(
                Sum(
                    'amount',
                    filter=Q(transaction_type=TransactionType.INCOME),
                ),
                zero,
                output_field=money,
            ),
            expense=Coalesce(
                Sum(
                    'amount',
                    filter=Q(transaction_type=TransactionType.EXPENSE),
                ),
                zero,
                output_field=money,
            ),
        )
        # A transfer leaves the source account with `amount` and reaches
        # the destination with `received_amount` (they differ only between
        # currencies). Transfers are never income or expenses.
        sent = self.transfers_out.aggregate(
            total=Coalesce(Sum('amount'), zero, output_field=money)
        )['total']
        received = self.transfers_in.aggregate(
            total=Coalesce(Sum('received_amount'), zero, output_field=money)
        )['total']
        balance = (
            self.initial_balance
            + totals['income']
            - totals['expense']
            - sent
            + received
        )
        # SQLite returns the sums with extra decimal places
        # (Decimal('2.67000000000')); keep the field's 2 places.
        return balance.quantize(CENT, rounding=ROUND_HALF_UP)

    def has_movements(self):
        """True if any transaction or transfer uses this account."""
        return (
            self.transactions.exists()
            or self.transfers_out.exists()
            or self.transfers_in.exists()
        )
