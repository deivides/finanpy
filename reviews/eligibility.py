"""Rules of "apto a avaliar" (PRD 6.10, RF68-RF70, RF75).

A user can review Finanpy when the e-mail is confirmed, the first-access
tutorial was completed or skipped, the account is at least
MIN_ACCOUNT_AGE_DAYS old, there are at least MIN_TRANSACTIONS transactions,
no review was sent and "Não perguntar mais" was not chosen.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Count
from django.utils import timezone

from profiles.models import Profile

MIN_ACCOUNT_AGE_DAYS = 7
MIN_TRANSACTIONS = 5
SNOOZE_DAYS = 30
REQUEST_EMAIL_AFTER_DAYS = 14
MIN_PUBLIC_REVIEWS = 3
MAX_PUBLIC_REVIEWS = 6


def eligible_users(now=None):
    """Queryset of the users that can review Finanpy right now."""
    now = now or timezone.now()
    return (
        get_user_model().objects
        .filter(
            is_active=True,
            email_verified=True,
            profile__onboarding_completed=True,
            profile__review_prompt_dismissed=False,
            review__isnull=True,
            date_joined__lte=now - timedelta(days=MIN_ACCOUNT_AGE_DAYS),
        )
        .annotate(transaction_count=Count('transactions', distinct=True))
        .filter(transaction_count__gte=MIN_TRANSACTIONS)
    )


def can_review(user, now=None):
    """True when `user` meets every criterion of "apto a avaliar"."""
    if not user.is_authenticated:
        return False
    return eligible_users(now).filter(pk=user.pk).exists()


def should_show_prompt(user, now=None):
    """True when the dashboard shows the review card (RF68-RF69).

    The user must be able to review (which already requires the tutorial
    to be over) and "Agora não" must not be active: the card comes back on
    the day `Profile.review_prompt_snoozed_until` is reached.
    """
    if not can_review(user, now):
        return False
    snoozed_until = (
        Profile.objects.filter(user=user)
        .values_list('review_prompt_snoozed_until', flat=True)
        .first()
    )
    today = timezone.localdate(now) if now else timezone.localdate()
    return snoozed_until is None or snoozed_until <= today


def users_for_review_request(now=None):
    """Users who get the single review request e-mail (RF70).

    Eligible users with at least REQUEST_EMAIL_AFTER_DAYS of account who
    never received the e-mail. "Agora não" does not block it; "Não
    perguntar mais" does (already part of `eligible_users`).
    """
    now = now or timezone.now()
    return (
        eligible_users(now)
        .filter(
            date_joined__lte=now - timedelta(days=REQUEST_EMAIL_AFTER_DAYS),
            profile__review_request_sent_at__isnull=True,
        )
        .select_related('profile')
        .order_by('pk')
    )
