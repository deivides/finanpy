from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class CategoryType(models.TextChoices):
    INCOME = 'income', _('Entrada')
    EXPENSE = 'expense', _('Saída')


class Category(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='categories',
        verbose_name=_('usuário'),
    )
    name = models.CharField(_('nome'), max_length=100)
    category_type = models.CharField(
        _('tipo'),
        max_length=10,
        choices=CategoryType.choices,
    )
    created_at = models.DateTimeField(_('criado em'), auto_now_add=True)
    updated_at = models.DateTimeField(_('atualizado em'), auto_now=True)

    class Meta:
        ordering = ['category_type', 'name']
        verbose_name = _('categoria')
        verbose_name_plural = _('categorias')
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name', 'category_type'],
                name='unique_user_category',
            ),
        ]

    def __str__(self):
        return self.name
