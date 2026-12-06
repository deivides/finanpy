from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Transfer(models.Model):
    """Money moved between two accounts of the same user.

    A transfer changes the balance of both accounts but is never income or
    expense, so it stays out of the month totals. `amount` is in the source
    account's currency and `received_amount` in the destination's; they are
    equal when both accounts use the same currency.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='transfers',
        verbose_name=_('usuário'),
    )
    # RESTRICT: deleting one account must not silently delete a transfer
    # and change the balance of the other account. Deleting the user still
    # works, because the transfers are deleted in the same operation.
    from_account = models.ForeignKey(
        'accounts.Account',
        on_delete=models.RESTRICT,
        related_name='transfers_out',
        verbose_name=_('conta de origem'),
    )
    to_account = models.ForeignKey(
        'accounts.Account',
        on_delete=models.RESTRICT,
        related_name='transfers_in',
        verbose_name=_('conta de destino'),
    )
    amount = models.DecimalField(
        _('valor enviado'),
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    received_amount = models.DecimalField(
        _('valor recebido'),
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    description = models.CharField(_('descrição'), max_length=200, blank=True)
    date = models.DateField(_('data'), default=timezone.localdate)
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = _('transferência')
        verbose_name_plural = _('transferências')
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(from_account=models.F('to_account')),
                name='transfer_accounts_differ',
            ),
        ]

    def __str__(self):
        return f'{self.from_account} → {self.to_account} - {self.amount}'

    @property
    def is_cross_currency(self):
        return self.from_account.currency != self.to_account.currency
