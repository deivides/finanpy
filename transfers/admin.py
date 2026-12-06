from django.contrib import admin

from .models import Transfer


@admin.register(Transfer)
class TransferAdmin(admin.ModelAdmin):
    list_display = (
        'date',
        'from_account',
        'to_account',
        'amount',
        'received_amount',
        'description',
        'user',
    )
    list_filter = ('date',)
    date_hierarchy = 'date'
    list_select_related = ('from_account', 'to_account', 'user')
    search_fields = ('description', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
