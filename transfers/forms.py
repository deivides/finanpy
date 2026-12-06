from django import forms
from django.utils.translation import gettext_lazy as _

from accounts.models import Account
from core.forms import StyledFormMixin
from transactions.forms import AMOUNT_MAX, AMOUNT_MIN, AccountChoiceField

from .models import Transfer

SAME_ACCOUNT_MESSAGE = _('Escolha uma conta de destino diferente da origem.')
RECEIVED_AMOUNT_REQUIRED_MESSAGE = _(
    'As contas têm moedas diferentes: informe o valor recebido na moeda '
    'da conta de destino.'
)


class TransferForm(StyledFormMixin, forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        # `user` is keyword-only, so it never reaches ModelForm.__init__.
        self.user = user
        super().__init__(*args, **kwargs)
        # Only the user's own accounts are valid choices. Without a user
        # nothing is offered, so data can never leak.
        if user is None:
            accounts = Account.objects.none()
        else:
            accounts = Account.objects.filter(user=user)
        for name in ('from_account', 'to_account'):
            self.fields[name].queryset = accounts
            self.fields[name].empty_label = _('Selecione uma conta')
        # A new transfer leaves the main account unless the user picks
        # another one (PRD RF46).
        if not self.instance.pk and 'from_account' not in self.initial:
            main = accounts.filter(is_main=True).first()
            if main is not None:
                self.initial['from_account'] = main.pk
        # Only needed between currencies; filled in clean() otherwise.
        self.fields['received_amount'].required = False
        for name in ('amount', 'received_amount'):
            self.fields[name].widget.attrs.update(
                {'min': AMOUNT_MIN, 'max': AMOUNT_MAX, 'step': '0.01'}
            )

    class Meta:
        model = Transfer
        fields = (
            'from_account',
            'to_account',
            'amount',
            'received_amount',
            'date',
            'description',
        )
        field_classes = {
            'from_account': AccountChoiceField,
            'to_account': AccountChoiceField,
        }
        labels = {
            'from_account': _('De'),
            'to_account': _('Para'),
            'amount': _('Valor'),
            'received_amount': _('Valor recebido'),
            'date': _('Data'),
            'description': _('Descrição'),
        }
        help_texts = {
            'amount': _('Na moeda da conta de origem.'),
            'received_amount': _(
                'Só para contas de moedas diferentes: o valor que chega na '
                'conta de destino, na moeda dela.'
            ),
            'description': _('Opcional. Ex.: reserva do aluguel.'),
        }
        widgets = {
            'date': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d',
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        from_account = cleaned_data.get('from_account')
        to_account = cleaned_data.get('to_account')
        if not (from_account and to_account):
            return cleaned_data
        if from_account == to_account:
            self.add_error(
                'to_account',
                forms.ValidationError(
                    SAME_ACCOUNT_MESSAGE, code='same_account'
                ),
            )
        elif from_account.currency == to_account.currency:
            # Same currency: the destination receives exactly what was sent.
            cleaned_data['received_amount'] = cleaned_data.get('amount')
        elif not cleaned_data.get('received_amount'):
            if 'received_amount' not in self.errors:
                self.add_error(
                    'received_amount',
                    forms.ValidationError(
                        RECEIVED_AMOUNT_REQUIRED_MESSAGE,
                        code='received_amount_required',
                    ),
                )
        return cleaned_data
