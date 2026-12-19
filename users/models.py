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
