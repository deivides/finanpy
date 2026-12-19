from django.contrib import admin, messages
from django.utils import timezone
from django.utils.text import Truncator
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from .models import Review, ReviewStatus


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Moderation of the reviews (PRD RF73): only approved ones go public."""

    list_display = (
        'user',
        'rating',
        'short_comment',
        'allow_publish',
        'status',
        'created_at',
        'moderated_at',
    )
    list_filter = ('status', 'rating', 'allow_publish')
    list_select_related = ('user',)
    search_fields = ('user__email',)
    readonly_fields = ('moderated_at', 'created_at', 'updated_at')
    actions = ('approve', 'reject')

    @admin.display(description=_('comentário'))
    def short_comment(self, obj):
        return Truncator(obj.comment).chars(60)

    def save_model(self, request, obj, form, change):
        # A status chosen in the change form is a moderation too.
        if 'status' in form.changed_data:
            obj.moderated_at = (
                None if obj.status == ReviewStatus.PENDING else timezone.now()
            )
        super().save_model(request, obj, form, change)

    @admin.action(description=_('Aprovar'))
    def approve(self, request, queryset):
        count = queryset.update(
            status=ReviewStatus.APPROVED, moderated_at=timezone.now(),
        )
        message = ngettext(
            '%(count)d avaliação aprovada.',
            '%(count)d avaliações aprovadas.',
            count,
        ) % {'count': count}
        self.message_user(request, message, messages.SUCCESS)

    @admin.action(description=_('Rejeitar'))
    def reject(self, request, queryset):
        count = queryset.update(
            status=ReviewStatus.REJECTED, moderated_at=timezone.now(),
        )
        message = ngettext(
            '%(count)d avaliação rejeitada.',
            '%(count)d avaliações rejeitadas.',
            count,
        ) % {'count': count}
        self.message_user(request, message, messages.SUCCESS)
