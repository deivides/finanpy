from django import forms
from django.db import transaction
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .models import Account

# Limits of DecimalField(max_digits=12, decimal_places=2). Negative values
# are allowed (overdraft). An explicit `min` gives the browser a fixed step
# base; without it the `value` attribute is used, so a re-rendered invalid
# value such as 10.123 would shift the accepted steps.
BALANCE_MIN = '-9999999999.99'
BALANCE_MAX = '9999999999.99'


MAIN_FIRST_HELP = _('A primeira conta cadastrada é a conta principal.')
MAIN_LOCKED_HELP = _(
    'Esta é a conta principal. Para trocar, marque outra conta como '
    'principal.'
)

CURRENCY_CHANGE_UNCONFIRMED_MESSAGE = (
    _(
        'Esta conta já tem transações ou transferências. Confirme a troca '
        'de moeda para salvar.'
    )
)


class AccountForm(StyledFormMixin, forms.ModelForm):
    # Only offered when editing an account that has transactions or
    # transfers (see
    # __init__): changing the currency does not convert any amount, it
    # only changes how they are read, so the user must confirm it.
    confirm_currency_change = forms.BooleanField(
        label=_('Confirmo a troca de moeda'),
        required=False,
        help_text=_(
            'Os valores da conta, das transações e das transferências não '
            'são convertidos: '
            'passam a ser lidos na nova moeda. Use para corrigir a moeda '
            'de uma conta cadastrada com a moeda errada.'
        ),
    )

    def __init__(self, *args, user=None, **kwargs):
        # `user` is keyword-only, so it never reaches ModelForm.__init__.
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['initial_balance'].widget.attrs.update(
            {'min': BALANCE_MIN, 'max': BALANCE_MAX, 'step': '0.01'}
        )
        if not (self.instance.pk and self.instance.has_movements()):
            del self.fields['confirm_currency_change']
        self._setup_is_main()

    def _setup_is_main(self):
        # The user always has exactly one main account while they have any
        # account. It cannot be unchecked: the user checks another account
        # instead. So the field is locked (checked) on the user's first
        # account and on the current main account.
        field = self.fields['is_main']
        if self.user is None:
            others = Account.objects.none()
        else:
            others = Account.objects.filter(user=self.user)
            if self.instance.pk:
                others = others.exclude(pk=self.instance.pk)
        if self.instance.is_main:
            field.disabled = True
            field.help_text = MAIN_LOCKED_HELP
        elif not others.exists():
            field.disabled = True
            field.initial = True
            field.help_text = MAIN_FIRST_HELP

    class Meta:
        model = Account
        fields = (
            'name',
            'bank_name',
            'account_type',
            'currency',
            'initial_balance',
            'is_main',
        )
        labels = {
            'name': _('Nome'),
            'bank_name': _('Banco'),
            'account_type': _('Tipo'),
            'currency': _('Moeda'),
            'initial_balance': _('Saldo inicial'),
            'is_main': _('Conta principal'),
        }
        help_texts = {
            'initial_balance': _('Saldo da conta no momento do cadastro.'),
            'is_main': _(
                'Conta usada por padrão em saídas e transferências. Ao '
                'marcar, ela substitui a conta principal atual.'
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        if (
            'confirm_currency_change' in self.fields
            and 'currency' in self.changed_data
            and not cleaned_data.get('confirm_currency_change')
        ):
            self.add_error(
                'confirm_currency_change',
                forms.ValidationError(
                    CURRENCY_CHANGE_UNCONFIRMED_MESSAGE,
                    code='currency_change_unconfirmed',
                ),
            )
        return cleaned_data

    def save(self, commit=True):
        account = super().save(commit=False)
        if not commit:
            return account
        with transaction.atomic():
            if account.is_main:
                # Only one main account per user (unique constraint): unset
                # the current one before saving the new one.
                Account.objects.filter(
                    user=account.user, is_main=True
                ).exclude(pk=account.pk).update(is_main=False)
            account.save()
            self._save_m2m()
        return account
