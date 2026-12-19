from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _

from .managers import UserManager


class User(AbstractUser):
    username = None
    email = models.EmailField(_('e-mail'), unique=True)
    # E-mail confirmation (PRD RF62-RF67). `email_verified` only goes from
    # False to True once, by the link; `verification_sent_at` is the last
    # time the link was sent and limits the resend (RF63). `db_default`
    # also covers rows inserted without the column (historical models).
    email_verified = models.BooleanField(
        _('e-mail confirmado'), default=False, db_default=False,
    )
    email_verified_at = models.DateTimeField(
        _('e-mail confirmado em'), null=True, blank=True,
    )
    verification_sent_at = models.DateTimeField(
        _('link de confirmação enviado em'), null=True, blank=True,
    )
    # E-mail change (RF79): the new address waits in `pending_email` until
    # its link is opened; `email_change_sent_at` limits the requests (RF81).
    # `db_default` covers rows inserted without the column (historical
    # models in the migration tests).
    pending_email = models.EmailField(
        _('novo e-mail pendente'), blank=True, default='', db_default='',
    )
    email_change_sent_at = models.DateTimeField(
        _('troca de e-mail pedida em'), null=True, blank=True,
    )
    # Terms of use and privacy policy accepted (RF84). Empty or different
    # from settings.TERMS_VERSION leads to the accept page.
    terms_version = models.CharField(
        _('versão dos termos aceita'), max_length=20, blank=True, default='',
        db_default='',
    )
    terms_accepted_at = models.DateTimeField(
        _('termos aceitos em'), null=True, blank=True,
    )
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = UserManager()

    class Meta:
        verbose_name = _('usuário')
        verbose_name_plural = _('usuários')

    def __str__(self):
        return self.email
