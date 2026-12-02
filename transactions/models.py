from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class TransactionType(models.TextChoices):
    INCOME = 'income', _('Entrada')
    EXPENSE = 'expense', _('Saída')


class Transaction(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name=_('usuário'),
    )
    account = models.ForeignKey(
        'accounts.Account',
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name=_('conta'),
    )
    category = models.ForeignKey(
        'categories.Category',
        on_delete=models.RESTRICT,
        related_name='transactions',
        verbose_name=_('categoria'),
    )
    description = models.CharField(_('descrição'), max_length=200)
    amount = models.DecimalField(
        _('valor'),
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    transaction_type = models.CharField(
        _('tipo'),
        max_length=10,
        choices=TransactionType.choices,
    )
    date = models.DateField(_('data'), default=timezone.localdate)
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = _('transação')
        verbose_name_plural = _('transações')

    def __str__(self):
        return f'{self.description} - {self.amount}'
