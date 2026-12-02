import functools
import zoneinfo

from django import forms
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .models import Profile


class UserNameForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ('first_name', 'last_name')
        labels = {
            'first_name': _('Nome'),
            'last_name': _('Sobrenome'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True


@functools.cache
def timezone_choices():
    """Every IANA time zone (from tzdata), sorted, as select choices."""
    return [(name, name) for name in sorted(zoneinfo.available_timezones())]


class ProfileForm(StyledFormMixin, forms.ModelForm):
    # A select instead of the model's free text: only names that
    # zoneinfo knows can be saved (PRD RF41).
    timezone = forms.ChoiceField(
        label=_('Fuso horário'),
        choices=timezone_choices,
        help_text=_('Define o que é "hoje" e o mês corrente no dashboard.'),
    )

    class Meta:
        model = Profile
        fields = ('phone', 'birth_date', 'language', 'timezone')
        labels = {
            'phone': _('Telefone'),
            'birth_date': _('Data de nascimento'),
            'language': _('Idioma'),
        }
        widgets = {
            'birth_date': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d',
            ),
        }
