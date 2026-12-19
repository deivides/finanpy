import logging
from datetime import date

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import DatabaseError, connection
from django.db.models import Avg, Count
from django.http import JsonResponse
from django.utils import timezone, translation
from django.utils.decorators import method_decorator
from django.utils.formats import date_format
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from accounts.models import Account
from core.currency import (
    ZERO,
    transaction_totals_by_currency,
    user_currencies,
)
from profiles.models import Profile
from reviews.eligibility import (
    MAX_PUBLIC_REVIEWS,
    MIN_PUBLIC_REVIEWS,
    should_show_prompt,
)
from reviews.models import Review, ReviewStatus
from transactions.models import Transaction

logger = logging.getLogger(__name__)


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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(public_reviews_context())
        return context


def public_reviews_context():
    """Section "O que dizem nossos usuários" of the home (PRD RF74-RF75).

    Only shown with at least MIN_PUBLIC_REVIEWS approved reviews that the
    users allowed to publish; it lists up to MAX_PUBLIC_REVIEWS of them,
    newest first. The average and the count consider every approved
    review. Returns an empty dict when the section is hidden.
    """
    approved = Review.objects.filter(status=ReviewStatus.APPROVED)
    publishable = approved.filter(allow_publish=True)
    if publishable.count() < MIN_PUBLIC_REVIEWS:
        return {}
    stats = approved.aggregate(average=Avg('rating'), total=Count('pk'))
    reviews = list(
        publishable.select_related('user')[:MAX_PUBLIC_REVIEWS]
    )
    for review in reviews:
        review.month = month_label(timezone.localtime(review.created_at))
    return {
        'public_reviews': reviews,
        'reviews_average': stats['average'],
        # Stars of the average, rounded half up (4.5 -> 5).
        'reviews_average_stars': int(stats['average'] + 0.5),
        'reviews_total': stats['total'],
    }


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


class RobotsTxtView(TemplateView):
    """robots.txt (PRD RNF20): only the home, terms and privacy policy."""

    template_name = 'robots.txt'
    content_type = 'text/plain'


@method_decorator(never_cache, name='dispatch')
class HealthView(View):
    """Health check for Docker and the external uptime monitor (RNF25).

    200 when the database answers, 503 otherwise. Public and without any
    data, so it can be polled from outside.
    """

    http_method_names = ['get', 'head']

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
                cursor.fetchone()
        except DatabaseError:
            logger.warning('Health check failed: database unavailable.')
            response = JsonResponse({'status': 'unavailable'}, status=503)
            # Already logged above: skip Django's ERROR log of every 5xx,
            # which would e-mail the ADMINS at each poll of the healthcheck
            # (every 30 seconds) while the database is down.
            response._has_been_logged = True
            return response
        return JsonResponse({'status': 'ok'})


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

        # Review card (RF68): never during the tutorial (already a rule of
        # should_show_prompt) and only while "Agora não" is not active.
        context['show_review_prompt'] = should_show_prompt(user)
        context['today'] = today
        context['month_label'] = month_label(today)
        context['accounts'] = accounts
        context['currency_totals'] = currency_totals
        context['recent_transactions'] = transactions.select_related(
            'account', 'category'
        )[:5]
        return context
