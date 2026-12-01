"""Totals grouped by currency.

Amounts of accounts in different currencies are never summed together:
every total (balance, income, expense) is computed per currency.
"""

from decimal import Decimal

from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce

from accounts.models import Account, Currency
from transactions.models import TransactionType

ZERO = Decimal('0')


def user_currencies(user):
    """Currencies of the user's accounts, in Currency declaration order.

    Users without accounts get the default currency (BRL), so the pages
    still show zeroed totals instead of nothing.
    """
    used = set(
        Account.objects.filter(user=user).values_list('currency', flat=True)
    )
    return [code for code in Currency.values if code in used] or [
        Currency.BRL
    ]


def transaction_totals_by_currency(transactions):
    """{currency: {'income': Decimal, 'expense': Decimal}} for a queryset."""
    money = DecimalField(max_digits=12, decimal_places=2)
    zero = Value(ZERO, output_field=money)
    rows = (
        transactions.order_by()  # the model ordering would split the groups
        .values('account__currency')
        .annotate(
            income=Coalesce(
                Sum(
                    'amount',
                    filter=Q(transaction_type=TransactionType.INCOME),
                ),
                zero,
                output_field=money,
            ),
            expense=Coalesce(
                Sum(
                    'amount',
                    filter=Q(transaction_type=TransactionType.EXPENSE),
                ),
                zero,
                output_field=money,
            ),
        )
    )
    return {
        row['account__currency']: {
            'income': row['income'],
            'expense': row['expense'],
        }
        for row in rows
    }
