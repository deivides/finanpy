"""Daily review request e-mail (PRD RF70), run by cron in production.

Sends a single e-mail to every user returned by
`reviews.eligibility.users_for_review_request` and records
`Profile.review_request_sent_at`, so nobody gets it twice. Links are built
from SITE_URL (there is no request) and the e-mail uses the language of
the user's profile. A failed send is logged and skipped: the batch goes on
and the user is tried again on the next run.
"""
from django.core.management.base import BaseCommand
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from profiles.models import Profile
from reviews.eligibility import users_for_review_request
from users.emails import absolute_url, send_user_email


def send_review_request_email(user):
    """Send the review request e-mail to `user`. Return True when sent."""
    return send_user_email(
        user,
        'review_request',
        _('Está gostando do Finanpy?'),
        {
            'action_url': absolute_url(reverse('review')),
            'dashboard_url': absolute_url(reverse('dashboard')),
        },
    )


class Command(BaseCommand):
    help = (
        'Send the review request e-mail (once per user) to the users who '
        'can review Finanpy.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='List the users who would get the e-mail, without sending.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        sent = failed = 0
        users = list(users_for_review_request())
        for user in users:
            if dry_run:
                self.stdout.write(user.email)
                continue
            if send_review_request_email(user):
                Profile.objects.filter(user=user).update(
                    review_request_sent_at=timezone.now(),
                )
                sent += 1
            else:
                failed += 1
                self.stderr.write(f'Could not send to {user.email}.')
        if dry_run:
            self.stdout.write(
                f'{len(users)} user(s) would get the e-mail (dry run).'
            )
            return
        self.stdout.write(self.style.SUCCESS(
            f'{sent} e-mail(s) sent, {failed} failure(s).'
        ))
