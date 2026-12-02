from django import forms
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .models import Account

# Limits of DecimalField(max_digits=12, decimal_places=2). Negative values
# are allowed (overdraft). An explicit `min` gives the browser a fixed step
# base; without it the `value` attribute is used, so a re-rendered invalid
# value such as 10.123 would shift the accepted steps.
BALANCE_MIN = '-9999999999.99'
BALANCE_MAX = '9999999999.99'


CURRENCY_CHANGE_UNCONFIRMED_MESSAGE = (
    _('Esta conta já tem transações. Confirme a troca de moeda para salvar.')
)


class AccountForm(StyledFormMixin, forms.ModelForm):
    # Only offered when editing an account that has transactions (see
    # __init__): changing the currency does not convert any amount, it
    # only changes how they are read, so the user must confirm it.
    confirm_currency_change = forms.BooleanField(
        label=_('Confirmo a troca de moeda'),
        required=False,
        help_text=_(
            'Os valores da conta e das transações não são convertidos: '
            'passam a ser lidos na nova moeda. Use para corrigir a moeda '
            'de uma conta cadastrada com a moeda errada.'
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['initial_balance'].widget.attrs.update(
            {'min': BALANCE_MIN, 'max': BALANCE_MAX, 'step': '0.01'}
        )
        if not (self.instance.pk and self.instance.transactions.exists()):
            del self.fields['confirm_currency_change']

    class Meta:
        model = Account
        fields = (
            'name',
            'bank_name',
            'account_type',
            'currency',
            'initial_balance',
        )
        labels = {
            'name': _('Nome'),
            'bank_name': _('Banco'),
            'account_type': _('Tipo'),
            'currency': _('Moeda'),
            'initial_balance': _('Saldo inicial'),
        }
        help_texts = {
            'initial_balance': _('Saldo da conta no momento do cadastro.'),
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
