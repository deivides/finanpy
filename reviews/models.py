from django.conf import settings
from django.core.validators import (
    MaxValueValidator,
    MinLengthValidator,
    MinValueValidator,
)
from django.db import models
from django.utils.translation import gettext_lazy as _

MIN_RATING = 1
MAX_RATING = 5
COMMENT_MIN_LENGTH = 10
COMMENT_MAX_LENGTH = 500


class ReviewStatus(models.TextChoices):
    """Moderation status (PRD RF73): only APPROVED reviews go public."""

    PENDING = 'pending', _('Pendente')
    APPROVED = 'approved', _('Aprovada')
    REJECTED = 'rejected', _('Rejeitada')


class Review(models.Model):
    """The user's review of Finanpy (PRD RF68-RF75): one per user.

    Every review starts PENDING and is moderated in the admin. The home
    page only shows APPROVED reviews with `allow_publish` (RF74). A change
    made by the user sends it back to PENDING (ReviewView, RF72).
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='review',
        verbose_name=_('usuário'),
    )
    rating = models.PositiveSmallIntegerField(
        _('nota'),
        validators=[
            MinValueValidator(MIN_RATING),
            MaxValueValidator(MAX_RATING),
        ],
    )
    comment = models.CharField(
        _('comentário'),
        max_length=COMMENT_MAX_LENGTH,
        validators=[MinLengthValidator(COMMENT_MIN_LENGTH)],
    )
    allow_publish = models.BooleanField(
        _('autoriza exibir na home'), default=False,
    )
    status = models.CharField(
        _('situação'),
        max_length=10,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )
    moderated_at = models.DateTimeField(
        _('moderada em'), null=True, blank=True,
    )
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    class Meta:
        verbose_name = _('avaliação')
        verbose_name_plural = _('avaliações')
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    rating__gte=MIN_RATING, rating__lte=MAX_RATING,
                ),
                name='review_rating_between_1_and_5',
            ),
        ]

    def __str__(self):
        return f'{self.user} ({self.rating}/{MAX_RATING})'

    @property
    def public_name(self):
        """First name and last name initial, as shown on the home: 'Maria S.'
        (RF71, RF75). Never the e-mail.
        """
        first_name = self.user.first_name.strip().split(' ')[0]
        last_name = self.user.last_name.strip()
        if not first_name:
            return str(_('Usuário do Finanpy'))
        if last_name:
            return f'{first_name} {last_name[0].upper()}.'
        return first_name
