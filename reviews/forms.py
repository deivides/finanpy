from django import forms
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .models import (
    COMMENT_MAX_LENGTH,
    COMMENT_MIN_LENGTH,
    MAX_RATING,
    MIN_RATING,
    Review,
)

# The template writes the accessible label of each radio ("1 estrela"...
# "5 estrelas") with {% blocktranslate count %}, in the active language.
RATING_CHOICES = [
    (value, str(value)) for value in range(MIN_RATING, MAX_RATING + 1)
]


class ReviewForm(StyledFormMixin, forms.ModelForm):
    """Review form (PRD RF71): rating, comment and publish authorization.

    The rating is a RadioSelect of real radios (keyboard navigation),
    drawn as stars by the `rating-input` class of the template.
    """

    rating = forms.TypedChoiceField(
        label=_('Nota'),
        choices=RATING_CHOICES,
        coerce=int,
        widget=forms.RadioSelect,
        error_messages={'required': _('Escolha uma nota de 1 a 5 estrelas.')},
    )
    comment = forms.CharField(
        label=_('Comentário'),
        min_length=COMMENT_MIN_LENGTH,
        max_length=COMMENT_MAX_LENGTH,
        widget=forms.Textarea(attrs={'rows': 5}),
        help_text=_('De 10 a 500 caracteres.'),
        error_messages={
            'min_length': _(
                'Escreva pelo menos %(limit_value)d caracteres '
                '(você escreveu %(show_value)d).'
            ),
            'max_length': _(
                'Escreva no máximo %(limit_value)d caracteres '
                '(você escreveu %(show_value)d).'
            ),
        },
    )
    allow_publish = forms.BooleanField(
        label=_(
            'Autorizo exibir minha avaliação, com meu primeiro nome e a '
            'inicial do sobrenome, na página inicial do Finanpy'
        ),
        required=False,
        initial=False,
    )

    class Meta:
        model = Review
        fields = ['rating', 'comment', 'allow_publish']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # The radios are visually hidden: the star label is what shows.
        self.fields['rating'].widget.attrs['class'] = 'sr-only'
