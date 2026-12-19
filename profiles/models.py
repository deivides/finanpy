from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

DEFAULT_TIMEZONE = 'America/Sao_Paulo'


class Theme(models.TextChoices):
    """Color theme of the interface. SYSTEM follows the device setting
    (`prefers-color-scheme`); visitors always get it.
    """

    SYSTEM = 'system', _('Sistema')
    LIGHT = 'light', _('Claro')
    DARK = 'dark', _('Escuro')


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        verbose_name=_('usuário'),
    )
    phone = models.CharField(_('telefone'), max_length=20, blank=True)
    birth_date = models.DateField(
        _('data de nascimento'), null=True, blank=True,
    )
    hide_balances = models.BooleanField(_('ocultar saldos'), default=False)
    # Interface language (PRD RF38) and time zone (RF41). The time zone is
    # an IANA name validated by ProfileForm against zoneinfo.
    language = models.CharField(
        _('idioma'),
        max_length=10,
        choices=settings.LANGUAGES,
        default=settings.LANGUAGE_CODE,
    )
    timezone = models.CharField(
        _('fuso horário'), max_length=64, default=DEFAULT_TIMEZONE,
    )
    theme = models.CharField(
        _('tema'), max_length=10, choices=Theme.choices, default=Theme.SYSTEM,
    )
    # First-access tutorial (PRD RF56-RF58): False while it is pending.
    # Completing or skipping it sets True; "Refazer tutorial" sets False.
    onboarding_completed = models.BooleanField(
        _('tutorial concluído'), default=False,
    )
    # Optional transfer mission offered at the end of the tutorial (RF59).
    onboarding_bonus = models.BooleanField(
        _('missão bônus aceita'), default=False,
    )
    # Keys of the contextual tips already seen (RF60-RF61), from
    # profiles.onboarding.TIP_KEYS.
    seen_tips = models.JSONField(_('dicas vistas'), default=list, blank=True)
    # Review prompt (PRD RF68-RF70, reviews.eligibility): "Agora não"
    # hides the dashboard card until this date; "Não perguntar mais" turns
    # off the card and the request e-mail; the e-mail is sent only once.
    review_prompt_snoozed_until = models.DateField(
        _('card de avaliação adiado até'), null=True, blank=True,
    )
    review_prompt_dismissed = models.BooleanField(
        _('não perguntar mais sobre a avaliação'), default=False,
    )
    review_request_sent_at = models.DateTimeField(
        _('pedido de avaliação enviado em'), null=True, blank=True,
    )
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    class Meta:
        verbose_name = _('perfil')
        verbose_name_plural = _('perfis')

    def __str__(self):
        return f'Perfil de {self.user}'
