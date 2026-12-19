import smtplib
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import Account
from categories.models import Category, CategoryType
from profiles.models import Profile
from reviews.eligibility import (
    MAX_PUBLIC_REVIEWS,
    MIN_ACCOUNT_AGE_DAYS,
    MIN_TRANSACTIONS,
    REQUEST_EMAIL_AFTER_DAYS,
    SNOOZE_DAYS,
    can_review,
    should_show_prompt,
    users_for_review_request,
)
from reviews.forms import ReviewForm
from reviews.models import Review, ReviewStatus
from transactions.models import Transaction, TransactionType

User = get_user_model()

PASSWORD = 'Sup3r-Segura-2026!'
THANKS_MESSAGE = (
    'Obrigado pela sua avaliação! Ela será analisada antes de aparecer no '
    'site.'
)
VALID_COMMENT = 'Organizou minhas finanças de vez.'


def create_user(email='maria@example.com', password=PASSWORD, **extra):
    extra.setdefault('first_name', 'Maria')
    extra.setdefault('last_name', 'Silva')
    extra.setdefault('email_verified', True)
    # Terms accepted, or TermsAcceptanceMiddleware redirects (18.5.5).
    extra.setdefault('terms_version', settings.TERMS_VERSION)
    return User.objects.create_user(email=email, password=password, **extra)


def make_eligible(user, days=MIN_ACCOUNT_AGE_DAYS + 1,
                  transactions=MIN_TRANSACTIONS):
    """Give `user` everything "apto a avaliar" needs (PRD 6.10)."""
    User.objects.filter(pk=user.pk).update(
        date_joined=timezone.now() - timedelta(days=days),
    )
    Profile.objects.filter(user=user).update(onboarding_completed=True)
    add_transactions(user, transactions)
    return user


def add_transactions(user, count):
    account = Account.objects.filter(user=user).first()
    if account is None:
        account = Account.objects.create(
            user=user, name='Carteira', is_main=True,
        )
    category = Category.objects.get_or_create(
        user=user, name='Mercado', category_type=CategoryType.EXPENSE,
    )[0]
    for number in range(count):
        Transaction.objects.create(
            user=user, account=account, category=category,
            description=f'Compra {number}', amount=Decimal('10.00'),
            transaction_type=TransactionType.EXPENSE,
        )


def create_review(user, **extra):
    extra.setdefault('rating', 5)
    extra.setdefault('comment', VALID_COMMENT)
    return Review.objects.create(user=user, **extra)


def review_data(**overrides):
    data = {'rating': '5', 'comment': VALID_COMMENT}
    data.update(overrides)
    return data


class ReviewModelTests(TestCase):
    """19.1.1: one review per user, rating between 1 and 5, defaults."""

    def setUp(self):
        self.user = create_user()

    def test_defaults_pending_and_not_published(self):
        review = create_review(self.user)
        self.assertEqual(review.status, ReviewStatus.PENDING)
        self.assertFalse(review.allow_publish)
        self.assertIsNone(review.moderated_at)
        self.assertIsNotNone(review.created_at)
        self.assertIsNotNone(review.updated_at)

    def test_rating_check_constraint(self):
        for rating in (0, 6):
            with self.subTest(rating=rating):
                with transaction.atomic(), self.assertRaises(IntegrityError):
                    create_review(self.user, rating=rating)

    def test_one_review_per_user(self):
        create_review(self.user)
        with transaction.atomic(), self.assertRaises(IntegrityError):
            create_review(self.user)

    def test_public_name_is_first_name_and_initial(self):
        review = create_review(self.user)
        self.assertEqual(review.public_name, 'Maria S.')
        self.user.first_name = 'Ana Clara'
        self.user.last_name = ''
        self.assertEqual(review.public_name, 'Ana')

    def test_deleting_user_deletes_review(self):
        create_review(self.user)
        self.user.delete()
        self.assertFalse(Review.objects.exists())


class EligibilityTests(TestCase):
    """19.7.1: each criterion of "apto a avaliar", in isolation."""

    def setUp(self):
        self.user = make_eligible(create_user())

    def test_eligible_user_can_review(self):
        self.assertTrue(can_review(self.user))
        self.assertTrue(should_show_prompt(self.user))

    def test_exactly_seven_days_is_enough(self):
        User.objects.filter(pk=self.user.pk).update(
            date_joined=timezone.now() - timedelta(days=MIN_ACCOUNT_AGE_DAYS),
        )
        self.assertTrue(can_review(self.user))

    def test_unverified_email(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=False)
        self.assertFalse(can_review(self.user))

    def test_tutorial_not_completed(self):
        Profile.objects.filter(user=self.user).update(
            onboarding_completed=False,
        )
        self.assertFalse(can_review(self.user))
        self.assertFalse(should_show_prompt(self.user))

    def test_account_younger_than_seven_days(self):
        User.objects.filter(pk=self.user.pk).update(
            date_joined=timezone.now() - timedelta(days=6),
        )
        self.assertFalse(can_review(self.user))

    def test_fewer_than_five_transactions(self):
        other = make_eligible(
            create_user(email='joao@example.com'),
            transactions=MIN_TRANSACTIONS - 1,
        )
        self.assertFalse(can_review(other))
        add_transactions(other, 1)
        self.assertTrue(can_review(other))

    def test_other_users_transactions_do_not_count(self):
        other = make_eligible(create_user(email='joao@example.com'),
                              transactions=0)
        self.assertFalse(can_review(other))

    def test_already_reviewed(self):
        create_review(self.user)
        self.assertFalse(can_review(self.user))

    def test_dismissed(self):
        Profile.objects.filter(user=self.user).update(
            review_prompt_dismissed=True,
        )
        self.assertFalse(can_review(self.user))

    def test_inactive_user(self):
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        self.assertFalse(can_review(self.user))

    def test_snooze_hides_prompt_until_the_date(self):
        today = timezone.localdate()
        Profile.objects.filter(user=self.user).update(
            review_prompt_snoozed_until=today + timedelta(days=1),
        )
        self.assertTrue(can_review(self.user))
        self.assertFalse(should_show_prompt(self.user))
        Profile.objects.filter(user=self.user).update(
            review_prompt_snoozed_until=today,
        )
        self.assertTrue(should_show_prompt(self.user))

    def test_request_needs_fourteen_days_and_no_previous_email(self):
        self.assertNotIn(self.user, users_for_review_request())
        User.objects.filter(pk=self.user.pk).update(
            date_joined=timezone.now()
            - timedelta(days=REQUEST_EMAIL_AFTER_DAYS),
        )
        self.assertIn(self.user, users_for_review_request())
        Profile.objects.filter(user=self.user).update(
            review_request_sent_at=timezone.now(),
        )
        self.assertNotIn(self.user, users_for_review_request())


class DashboardPromptTests(TestCase):
    """19.7.1: review card on the dashboard, "Agora não" and "Não
    perguntar mais".
    """

    def setUp(self):
        self.user = make_eligible(create_user())
        self.client.force_login(self.user)
        self.dashboard_url = reverse('dashboard')
        self.url = reverse('review_prompt_update')

    def profile(self):
        return Profile.objects.get(user=self.user)

    def test_card_shown_to_eligible_user(self):
        response = self.client.get(self.dashboard_url)
        self.assertContains(response, 'data-review-prompt')
        self.assertContains(response, 'Está gostando do Finanpy?')
        self.assertContains(response, f'href="{reverse("review")}"')
        self.assertContains(response, 'value="snooze"')
        self.assertContains(response, 'value="dismiss"')

    def test_card_hidden_during_tutorial(self):
        Profile.objects.filter(user=self.user).update(
            onboarding_completed=False,
        )
        response = self.client.get(self.dashboard_url)
        self.assertTrue(response.wsgi_request.onboarding_active)
        self.assertNotContains(response, 'data-review-prompt')

    def test_card_hidden_for_not_eligible_user(self):
        other = create_user(email='joao@example.com')
        self.client.force_login(other)
        response = self.client.get(self.dashboard_url)
        self.assertNotContains(response, 'data-review-prompt')

    def test_card_hidden_after_review(self):
        create_review(self.user)
        response = self.client.get(self.dashboard_url)
        self.assertNotContains(response, 'data-review-prompt')

    def test_snooze_hides_card_for_thirty_days(self):
        response = self.client.post(
            self.url, {'action': 'snooze', 'next': self.dashboard_url},
            follow=True,
        )
        self.assertRedirects(response, self.dashboard_url)
        self.assertContains(
            response, 'Tudo bem! Vamos perguntar de novo daqui a 30 dias.',
        )
        self.assertNotContains(response, 'data-review-prompt')
        self.assertEqual(
            self.profile().review_prompt_snoozed_until,
            timezone.localdate() + timedelta(days=SNOOZE_DAYS),
        )
        self.assertFalse(self.profile().review_prompt_dismissed)

        # Comes back when the date is reached.
        Profile.objects.filter(user=self.user).update(
            review_prompt_snoozed_until=timezone.localdate(),
        )
        response = self.client.get(self.dashboard_url)
        self.assertContains(response, 'data-review-prompt')

    def test_dismiss_hides_card_for_good(self):
        response = self.client.post(
            self.url, {'action': 'dismiss', 'next': self.dashboard_url},
            follow=True,
        )
        self.assertRedirects(response, self.dashboard_url)
        self.assertContains(
            response, 'Combinado, não vamos mais pedir sua avaliação.',
        )
        self.assertTrue(self.profile().review_prompt_dismissed)
        self.assertNotContains(response, 'data-review-prompt')
        self.assertNotIn(self.user, users_for_review_request(
            timezone.now() + timedelta(days=30),
        ))

    def test_returns_to_safe_next(self):
        next_url = reverse('transaction_list')
        response = self.client.post(
            self.url, {'action': 'snooze', 'next': next_url},
        )
        self.assertRedirects(response, next_url)

    def test_unsafe_next_goes_to_dashboard(self):
        response = self.client.post(
            self.url, {'action': 'snooze', 'next': 'https://evil.example'},
        )
        self.assertRedirects(response, self.dashboard_url)

    def test_unknown_action_changes_nothing(self):
        self.client.post(self.url, {'action': 'other'})
        profile = self.profile()
        self.assertIsNone(profile.review_prompt_snoozed_until)
        self.assertFalse(profile.review_prompt_dismissed)

    def test_post_and_login_required(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.client.logout()
        response = self.client.post(self.url, {'action': 'dismiss'})
        self.assertRedirects(
            response, f'{reverse("login")}?next={self.url}',
            fetch_redirect_response=False,
        )


class ReviewFormTests(TestCase):
    """19.7.2: form validations."""

    def test_valid_form(self):
        form = ReviewForm(data=review_data())
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.cleaned_data['allow_publish'])

    def test_rating_is_required_and_between_1_and_5(self):
        for rating in ('', '0', '6', 'abc'):
            with self.subTest(rating=rating):
                form = ReviewForm(data=review_data(rating=rating))
                self.assertFalse(form.is_valid())
                self.assertIn('rating', form.errors)

    def test_every_rating_from_1_to_5_is_accepted(self):
        for rating in range(1, 6):
            with self.subTest(rating=rating):
                form = ReviewForm(data=review_data(rating=str(rating)))
                self.assertTrue(form.is_valid())
                self.assertEqual(form.cleaned_data['rating'], rating)

    def test_comment_length_limits(self):
        cases = {
            '': False,
            'x' * 9: False,
            'x' * 10: True,
            'x' * 500: True,
            'x' * 501: False,
        }
        for comment, valid in cases.items():
            with self.subTest(length=len(comment)):
                form = ReviewForm(data=review_data(comment=comment))
                self.assertEqual(form.is_valid(), valid)

    def test_allow_publish_is_unchecked_by_default(self):
        form = ReviewForm()
        self.assertNotIn('checked', str(form['allow_publish']))

    def test_rating_uses_radio_buttons(self):
        form = ReviewForm()
        self.assertEqual(len(list(form['rating'])), 5)
        self.assertIn('type="radio"', str(form['rating']))


class ReviewViewTests(TestCase):
    """19.7.2: create, edit, delete, unverified e-mail and isolation."""

    def setUp(self):
        self.user = create_user()
        self.other = create_user(email='joao@example.com', first_name='João')
        self.url = reverse('review')
        self.delete_url = reverse('review_delete')
        self.client.force_login(self.user)

    def test_get_shows_empty_form(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Avaliar o Finanpy')
        self.assertContains(response, 'class="rating-input"')
        self.assertContains(response, 'type="radio"', count=5)
        self.assertContains(response, '1 estrela<')
        self.assertContains(response, '5 estrelas<')
        self.assertNotContains(response, ' checked')
        self.assertContains(response, 'Enviar avaliação')

    def test_create_review(self):
        response = self.client.post(self.url, review_data(), follow=True)
        self.assertRedirects(response, self.url)
        self.assertContains(response, THANKS_MESSAGE)
        review = Review.objects.get(user=self.user)
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.comment, VALID_COMMENT)
        self.assertFalse(review.allow_publish)
        self.assertEqual(review.status, ReviewStatus.PENDING)

    def test_create_with_publish_authorization(self):
        self.client.post(self.url, review_data(allow_publish='on'))
        self.assertTrue(Review.objects.get(user=self.user).allow_publish)

    def test_invalid_post_shows_errors(self):
        response = self.client.post(
            self.url, review_data(rating='', comment='curto'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Escolha uma nota de 1 a 5 estrelas.')
        self.assertContains(response, 'Escreva pelo menos 10 caracteres')
        self.assertFalse(Review.objects.exists())

    def test_second_post_edits_the_same_review(self):
        self.client.post(self.url, review_data())
        self.client.post(self.url, review_data(rating='3'))
        self.assertEqual(Review.objects.filter(user=self.user).count(), 1)
        self.assertEqual(Review.objects.get(user=self.user).rating, 3)

    def test_existing_review_is_shown_for_edit(self):
        create_review(self.user, rating=4)
        response = self.client.get(self.url)
        self.assertContains(response, 'Minha avaliação')
        self.assertContains(response, VALID_COMMENT)
        self.assertContains(response, 'value="4"')
        self.assertContains(response, 'required checked')
        self.assertContains(response, 'data-review-status="pending"')
        self.assertContains(response, f'href="{self.delete_url}"')

    def test_edit_sends_moderated_review_back_to_pending(self):
        review = create_review(
            self.user, status=ReviewStatus.APPROVED,
            moderated_at=timezone.now(), allow_publish=True,
        )
        response = self.client.post(
            self.url, review_data(comment='Mudei de ideia, ótimo app.'),
            follow=True,
        )
        self.assertContains(response, THANKS_MESSAGE)
        review.refresh_from_db()
        self.assertEqual(review.status, ReviewStatus.PENDING)
        self.assertIsNone(review.moderated_at)
        self.assertEqual(review.comment, 'Mudei de ideia, ótimo app.')
        # The checkbox was not sent: authorization withdrawn.
        self.assertFalse(review.allow_publish)

    def test_delete_confirmation_and_delete(self):
        create_review(self.user)
        response = self.client.get(self.delete_url)
        self.assertContains(response, 'Excluir avaliação')
        self.assertContains(response, VALID_COMMENT)
        response = self.client.post(self.delete_url, follow=True)
        self.assertRedirects(response, reverse('dashboard'))
        self.assertContains(response, 'Avaliação excluída com sucesso.')
        self.assertFalse(Review.objects.filter(user=self.user).exists())

    def test_delete_without_review_is_404(self):
        self.assertEqual(self.client.get(self.delete_url).status_code, 404)
        self.assertEqual(self.client.post(self.delete_url).status_code, 404)

    def test_unverified_email_sees_notice_without_form(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=False)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-review-email-unverified')
        self.assertContains(response, 'confirme primeiro o seu e-mail')
        self.assertNotContains(response, 'name="rating"')
        self.assertNotContains(response, 'Enviar avaliação')

    def test_unverified_email_cannot_post(self):
        User.objects.filter(pk=self.user.pk).update(email_verified=False)
        response = self.client.post(self.url, review_data())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-review-email-unverified')
        self.assertFalse(Review.objects.exists())

    def test_isolation(self):
        other_review = create_review(self.other, comment='Segredo do João.')
        response = self.client.get(self.url)
        self.assertNotContains(response, 'Segredo do João.')
        self.assertContains(response, 'Enviar avaliação')

        self.assertEqual(self.client.get(self.delete_url).status_code, 404)
        self.client.post(self.url, review_data(rating='1'))
        other_review.refresh_from_db()
        self.assertEqual(other_review.rating, 5)
        self.assertEqual(other_review.comment, 'Segredo do João.')
        self.assertEqual(Review.objects.get(user=self.user).rating, 1)

        self.client.post(self.delete_url)
        self.assertTrue(Review.objects.filter(pk=other_review.pk).exists())

    def test_login_required(self):
        self.client.logout()
        for url in (self.url, self.delete_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(
                    response, f'{reverse("login")}?next={url}',
                    fetch_redirect_response=False,
                )


class ProfileReviewLinkTests(TestCase):
    """19.3.5: "Minha avaliação" in the profile."""

    def setUp(self):
        self.user = create_user()
        self.client.force_login(self.user)
        self.url = reverse('profile')

    def test_hidden_when_user_cannot_review(self):
        response = self.client.get(self.url)
        self.assertNotContains(response, 'data-review-link')

    def test_shown_when_user_can_review(self):
        make_eligible(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, 'data-review-link')
        self.assertContains(response, 'Minha avaliação')

    def test_shown_when_user_has_review(self):
        create_review(self.user)
        response = self.client.get(self.url)
        self.assertContains(response, 'data-review-link')
        self.assertContains(response, f'href="{reverse("review")}"')


@override_settings(SITE_URL='https://finanpy.example.com')
class SendReviewRequestsCommandTests(TestCase):
    """19.7.3: the send_review_requests command."""

    def setUp(self):
        self.user = make_eligible(
            create_user(), days=REQUEST_EMAIL_AFTER_DAYS + 1,
        )

    def run_command(self, *args):
        out = StringIO()
        call_command(
            'send_review_requests', *args, stdout=out, stderr=StringIO(),
        )
        return out.getvalue()

    def sent_at(self, user):
        return Profile.objects.get(user=user).review_request_sent_at

    def test_sends_once(self):
        self.run_command()
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ['maria@example.com'])
        self.assertEqual(message.subject, 'Está gostando do Finanpy?')
        self.assertIsNotNone(self.sent_at(self.user))

        self.run_command()
        self.assertEqual(len(mail.outbox), 1)

    def test_text_and_html_with_site_url_links(self):
        self.run_command()
        message = mail.outbox[0]
        review_url = 'https://finanpy.example.com/review/'
        self.assertIn(review_url, message.body)
        self.assertIn('https://finanpy.example.com/dashboard/', message.body)
        self.assertIn('Não perguntar mais', message.body)
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, 'text/html')
        self.assertIn(f'href="{review_url}"', html)
        self.assertIn('https://finanpy.example.com/terms/', html)

    def test_respects_dismissed(self):
        Profile.objects.filter(user=self.user).update(
            review_prompt_dismissed=True,
        )
        self.run_command()
        self.assertEqual(len(mail.outbox), 0)
        self.assertIsNone(self.sent_at(self.user))

    def test_snoozed_user_still_gets_the_email(self):
        Profile.objects.filter(user=self.user).update(
            review_prompt_snoozed_until=timezone.localdate()
            + timedelta(days=10),
        )
        self.run_command()
        self.assertEqual(len(mail.outbox), 1)

    def test_skips_user_who_already_reviewed(self):
        create_review(self.user)
        self.run_command()
        self.assertEqual(len(mail.outbox), 0)

    def test_skips_account_younger_than_fourteen_days(self):
        User.objects.filter(pk=self.user.pk).update(
            date_joined=timezone.now() - timedelta(days=10),
        )
        self.run_command()
        self.assertEqual(len(mail.outbox), 0)

    def test_skips_not_eligible_users(self):
        create_user(email='joao@example.com')
        self.run_command()
        self.assertEqual(
            [message.to for message in mail.outbox], [['maria@example.com']],
        )

    def test_dry_run_lists_without_sending(self):
        output = self.run_command('--dry-run')
        self.assertIn('maria@example.com', output)
        self.assertEqual(len(mail.outbox), 0)
        self.assertIsNone(self.sent_at(self.user))

    def test_profile_language(self):
        Profile.objects.filter(user=self.user).update(language='en-gb')
        self.run_command()
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Enjoying Finanpy?')
        self.assertIn('Maria, are you enjoying Finanpy?', message.body)
        self.assertIn('Review Finanpy', message.body)

    def test_failure_does_not_stop_the_batch(self):
        other = make_eligible(
            create_user(email='joao@example.com', first_name='João'),
            days=REQUEST_EMAIL_AFTER_DAYS + 1,
        )
        with (
            mock.patch(
                'users.emails.EmailMultiAlternatives.send',
                side_effect=[smtplib.SMTPException('down'), 1],
            ),
            self.assertLogs('users.emails', level='ERROR'),
        ):
            self.run_command()
        self.assertIsNone(self.sent_at(self.user))
        self.assertIsNotNone(self.sent_at(other))
        # The failed user is tried again on the next run.
        self.run_command()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['maria@example.com'])


class ReviewAdminTests(TestCase):
    """19.7.4: admin moderation actions."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com', password=PASSWORD,
            terms_version=settings.TERMS_VERSION,
        )
        self.client.force_login(self.admin)
        self.url = reverse('admin:reviews_review_changelist')
        self.first = create_review(create_user())
        self.second = create_review(create_user(email='joao@example.com'))

    def run_action(self, action, *reviews):
        return self.client.post(self.url, {
            'action': action,
            '_selected_action': [review.pk for review in reviews],
        }, follow=True)

    def test_changelist_filters_and_search(self):
        response = self.client.get(self.url, {'q': 'joao@'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context['cl'].queryset), [self.second],
        )
        response = self.client.get(self.url)
        for name in ('status__exact', 'rating', 'allow_publish__exact'):
            with self.subTest(filter=name):
                self.assertContains(response, f'?{name}=')

    def test_approve_action(self):
        response = self.run_action('approve', self.first, self.second)
        self.assertContains(response, '2 avaliações aprovadas.')
        for review in (self.first, self.second):
            review.refresh_from_db()
            self.assertEqual(review.status, ReviewStatus.APPROVED)
            self.assertIsNotNone(review.moderated_at)

    def test_reject_action(self):
        response = self.run_action('reject', self.first)
        self.assertContains(response, '1 avaliação rejeitada.')
        self.first.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual(self.first.status, ReviewStatus.REJECTED)
        self.assertIsNotNone(self.first.moderated_at)
        self.assertEqual(self.second.status, ReviewStatus.PENDING)
        self.assertIsNone(self.second.moderated_at)


class HomeReviewsTests(TestCase):
    """19.7.4: section "O que dizem nossos usuários" on the home."""

    def setUp(self):
        self.url = reverse('home')
        self.count = 0

    def add(self, rating=5, status=ReviewStatus.APPROVED, allow_publish=True,
            comment=None, first_name='Maria', last_name='Silva'):
        self.count += 1
        user = create_user(
            email=f'user{self.count}@example.com',
            first_name=first_name, last_name=last_name,
        )
        return create_review(
            user, rating=rating, status=status, allow_publish=allow_publish,
            comment=comment or f'Comentário número {self.count}.',
        )

    def test_hidden_with_fewer_than_three_publishable(self):
        self.add()
        self.add()
        self.add(allow_publish=False)
        self.add(status=ReviewStatus.PENDING)
        response = self.client.get(self.url)
        self.assertNotContains(response, 'data-public-reviews')
        self.assertNotContains(response, 'O que dizem nossos usuários')

    def test_only_approved_and_authorized_are_listed(self):
        for _number in range(3):
            self.add()
        self.add(allow_publish=False, comment='Não autorizado aqui.')
        self.add(status=ReviewStatus.PENDING, comment='Pendente aqui.')
        self.add(status=ReviewStatus.REJECTED, comment='Rejeitado aqui.')
        response = self.client.get(self.url)
        self.assertContains(response, 'O que dizem nossos usuários')
        self.assertContains(response, 'data-review-card', count=3)
        for text in ('Não autorizado', 'Pendente aqui', 'Rejeitado aqui'):
            self.assertNotContains(response, text)

    def test_average_and_count_use_every_approved_review(self):
        self.add(rating=5)
        self.add(rating=5)
        self.add(rating=4)
        self.add(rating=1, allow_publish=False)
        self.add(rating=1, status=ReviewStatus.REJECTED)
        response = self.client.get(self.url)
        self.assertEqual(response.context['reviews_total'], 4)
        self.assertEqual(response.context['reviews_average'], 3.75)
        self.assertContains(response, '3,8')
        self.assertContains(response, 'baseado em 4 avaliações')
        self.assertContains(response, 'aria-label="Nota média: 3,8 de 5')

    def test_limit_of_six_newest_first(self):
        reviews = [self.add() for _number in range(MAX_PUBLIC_REVIEWS + 2)]
        response = self.client.get(self.url)
        self.assertContains(
            response, 'data-review-card', count=MAX_PUBLIC_REVIEWS,
        )
        shown = response.context['public_reviews']
        self.assertEqual(shown[0], reviews[-1])
        self.assertNotIn(reviews[0], shown)
        self.assertEqual(response.context['reviews_total'], 8)

    def test_card_shows_short_name_stars_and_comment(self):
        for _number in range(2):
            self.add()
        self.add(rating=4, first_name='Ana', last_name='Pereira',
                 comment='Gostei muito do dashboard.')
        response = self.client.get(self.url)
        self.assertContains(response, 'Ana P.')
        self.assertNotContains(response, 'Pereira')
        self.assertNotContains(response, '@example.com')
        self.assertContains(response, 'Gostei muito do dashboard.')
        self.assertContains(response, 'aria-label="4 de 5 estrelas"')

    def test_english(self):
        for rating in (5, 5, 4):
            self.add(rating=rating, comment='Comentário não traduzido.')
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'en-gb'
        response = self.client.get(self.url)
        self.assertContains(response, 'What our users say')
        self.assertContains(response, '4.7')
        self.assertContains(response, 'based on 3 reviews')
        self.assertContains(response, 'aria-label="5 out of 5 stars"')
        # User comments are never translated (RF43).
        self.assertContains(response, 'Comentário não traduzido.')
