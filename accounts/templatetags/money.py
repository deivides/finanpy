from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template
from django.utils.formats import number_format

from accounts.models import CURRENCY_SYMBOLS, Currency

register = template.Library()

CENT = Decimal('0.01')
# U+2212 (minus sign), the same sign the templates use for expenses.
MINUS = '−'


@register.filter
def currency_symbol(currency):
    """Symbol of an ISO 4217 code: 'EUR' -> '€'. Unknown codes as is."""
    return CURRENCY_SYMBOLS.get(currency or Currency.BRL, currency)


@register.filter
def money(value, currency=Currency.BRL):
    """Format an amount in a currency: 1234.5|money:'EUR' -> '€ 1.234,50'.

    Negative values get a leading minus sign (−R$ 50,00). The number uses
    the active locale (pt-BR: '.' for thousands, ',' for decimals). Signs
    for income (+) and expense (−) stay in the templates, because there the
    amount is always positive.
    """
    try:
        amount = Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        return ''
    sign = MINUS if amount < 0 else ''
    number = number_format(
        abs(amount), decimal_pos=2, use_l10n=True, force_grouping=True
    )
    return f'{sign}{currency_symbol(currency)} {number}'
