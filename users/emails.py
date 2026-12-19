"""E-mails of the users app (PRD RF62-RF66, section 9.10).

Each e-mail has a plain text and an HTML version (inline styles), is
rendered in the language of the user's profile and is sent synchronously
from DEFAULT_FROM_EMAIL. A failure never undoes the user's action: it is
logged and the function returns False.
"""
import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _

from profiles.models import Profile

from .tokens import EMAIL_VERIFICATION_TIMEOUT, email_verification_token

logger = logging.getLogger(__name__)


def absolute_url(path, request=None):
    """Full URL of `path`: from the request or, without one, SITE_URL."""
    if request is not None:
        return request.build_absolute_uri(path)
    return f'{settings.SITE_URL}{path}'


def user_language(user):
    """Language of the user's profile (RF38), or the site default."""
    language = (
        Profile.objects.filter(user=user)
        .values_list('language', flat=True)
        .first()
    )
    return language or settings.LANGUAGE_CODE


def send_user_email(user, template_name, subject, context):
    """Render `emails/<template_name>.txt/.html` and send them to `user`.

    `subject` is a lazy translation, evaluated in the profile language.
    Return True when the e-mail was sent.
    """
    try:
        with translation.override(user_language(user)):
            context = {'user': user, 'subject': str(subject), **context}
            text_body = render_to_string(
                f'emails/{template_name}.txt', context,
            )
            html_body = render_to_string(
                f'emails/{template_name}.html', context,
            )
            message = EmailMultiAlternatives(
                subject=context['subject'],
                body=text_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email],
            )
            message.attach_alternative(html_body, 'text/html')
            message.send()
    except Exception:
        logger.exception(
            'Could not send the %s e-mail to user %s.', template_name, user.pk,
        )
        return False
    return True


def send_verification_email(user, request=None):
    """Send the confirmation link (RF62). Return True when sent."""
    path = reverse(
        'verify_email',
        kwargs={
            'uidb64': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': email_verification_token.make_token(user),
        },
    )
    return send_user_email(
        user,
        'verify_email',
        _('Confirme seu e-mail no Finanpy'),
        {
            'action_url': absolute_url(path, request),
            'valid_days': EMAIL_VERIFICATION_TIMEOUT // 86400,
        },
    )


def send_welcome_email(user, request=None):
    """Send the welcome e-mail with the first steps (RF65)."""
    return send_user_email(
        user,
        'welcome',
        _('Boas-vindas ao Finanpy'),
        {'action_url': absolute_url(reverse('dashboard'), request)},
    )
