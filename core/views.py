from datetime import date

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone, translation
from django.utils.formats import date_format
from django.views.generic import TemplateView

from accounts.models import Account
from core.currency import (
    ZERO,
    transaction_totals_by_currency,
    user_currencies,
)
from profiles.models import Profile
from transactions.models import Transaction


class UserQuerySetMixin:
    """Restrict the view queryset to objects owned by the logged-in user.

    Use it in List/Detail/Update/Delete views of models with a `user` FK,
    always combined with `LoginRequiredMixin` placed before it in the MRO:
    `class AccountListView(LoginRequiredMixin, UserQuerySetMixin, ListView)`.
    Objects of other users fall outside the queryset, so they return 404.
    """

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)


class UserFormKwargsMixin:
    """Pass the logged-in user to the form as the `user` keyword argument.

    Required by forms that validate or filter data per user: the category
    create/update views (`CategoryForm` duplicate check) and the
    transaction create/update views (account/category querysets).
    """

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


def month_label(day):
    """Month and year in the active language: 'dezembro de 2026' in pt-br
    (month names are lowercase in Portuguese sentences) and
    'December 2026' in English.
    """
    label = date_format(day, 'YEAR_MONTH_FORMAT')
    if translation.get_language().startswith('pt'):
        return label.lower()
    return label


class BalanceVisibilityMixin:
    """Add `hide_balances` (the user's preference) to the template context.

    Templates that show account balances mask them when it is True. A user
    without a profile sees the balances (the field defaults to False).
    """

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['hide_balances'] = Profile.objects.filter(
            user=self.request.user, hide_balances=True
        ).exists()
        return context


class HomeView(TemplateView):
    template_name = 'home.html'


class LegalPageMixin:
    """Date of the current terms version, shown as "Última atualização"."""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['updated_on'] = date.fromisoformat(settings.TERMS_VERSION)
        return context


class TermsView(LegalPageMixin, TemplateView):
    """Public terms of use (PRD RF83)."""

    template_name = 'legal/terms.html'


class PrivacyView(LegalPageMixin, TemplateView):
    """Public privacy policy (PRD RF83)."""

    template_name = 'legal/privacy.html'


class DashboardView(LoginRequiredMixin, BalanceVisibilityMixin, TemplateView):
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = timezone.localdate()
        currencies = user_currencies(user)

        # Account.balance runs one aggregate query per account, so compute
        # it once here and keep it on the instance for the template.
        accounts = list(Account.objects.filter(user=user))
        balances = dict.fromkeys(currencies, ZERO)
        for account in accounts:
            account.current_balance = account.balance
            balances[account.currency] += account.current_balance

        transactions = Transaction.objects.filter(user=user)
        month_totals = transaction_totals_by_currency(
            transactions.filter(date__year=today.year, date__month=today.month)
        )

        # One row per currency: amounts of different currencies are never
        # summed together.
        currency_totals = []
        for currency in currencies:
            month = month_totals.get(
                currency, {'income': ZERO, 'expense': ZERO}
            )
            currency_totals.append({
                'currency': currency,
                'balance': balances[currency],
                'income': month['income'],
                'expense': month['expense'],
                'result': month['income'] - month['expense'],
            })

        context['today'] = today
        context['month_label'] = month_label(today)
        context['accounts'] = accounts
        context['currency_totals'] = currency_totals
        context['recent_transactions'] = transactions.select_related(
            'account', 'category'
        )[:5]
        return context
