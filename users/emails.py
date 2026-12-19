"""E-mails of the users app (PRD RF62-RF66, RF76-RF86, section 9.10).

Each e-mail has a plain text and an HTML version (inline styles), is
rendered in the language and time zone of the user's profile and is sent
synchronously from DEFAULT_FROM_EMAIL. A failure never undoes the user's
action: it is logged and the function returns False.
"""
import logging
import zoneinfo

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import gettext_lazy as _

from profiles.models import Profile

from .tokens import (
    EMAIL_CHANGE_TIMEOUT,
    EMAIL_VERIFICATION_TIMEOUT,
    email_change_token,
    email_verification_token,
)

logger = logging.getLogger(__name__)


def absolute_url(path, request=None):
    """Full URL of `path`: from the request or, without one, SITE_URL."""
    if request is not None:
        return request.build_absolute_uri(path)
    return f'{settings.SITE_URL}{path}'


def user_preferences(user):
    """(language, time zone) of the user's profile, or the site defaults."""
    values = (
        Profile.objects.filter(user=user)
        .values_list('language', 'timezone')
        .first()
    )
    language, time_zone = values or ('', '')
    return (
        language or settings.LANGUAGE_CODE,
        time_zone or settings.TIME_ZONE,
    )


def user_language(user):
    """Language of the user's profile (RF38), or the site default."""
    return user_preferences(user)[0]


def mask_email(email):
    """Partially hidden address for the alerts: 'no***@exemplo.com' (RF82)."""
    local, _at, domain = email.partition('@')
    visible = local[:2] if len(local) > 2 else local[:1]
    return f'{visible}***@{domain}'


def _zone(name):
    try:
        return zoneinfo.ZoneInfo(name)
    except (zoneinfo.ZoneInfoNotFoundError, ValueError):
        return zoneinfo.ZoneInfo(settings.TIME_ZONE)


def send_user_email(
    user, template_name, subject, context, request=None, to=None,
    preferences=None,
):
    """Render `emails/<template_name>.txt/.html` and send them.

    The e-mail goes to `to` (default: the user's e-mail), in the language
    and time zone of `preferences` (default: read from the profile).
    `subject` is a lazy translation, evaluated in that language. Every
    e-mail gets the links of the footer (terms, privacy, contact).
    Return True when the e-mail was sent.
    """
    try:
        language, time_zone = preferences or user_preferences(user)
        with (
            translation.override(language),
            timezone.override(_zone(time_zone)),
        ):
            context = {
                'user': user,
                'subject': str(subject),
                'terms_url': absolute_url(reverse('terms'), request),
                'privacy_url': absolute_url(reverse('privacy'), request),
                'contact_email': settings.CONTACT_EMAIL,
                **context,
            }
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
                to=to or [user.email],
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
        request=request,
    )


def send_welcome_email(user, request=None):
    """Send the welcome e-mail with the first steps (RF65)."""
    return send_user_email(
        user,
        'welcome',
        _('Boas-vindas ao Finanpy'),
        {'action_url': absolute_url(reverse('dashboard'), request)},
        request=request,
    )


def send_password_reset_email(user, action_url, request=None):
    """Send the link to create a new password (RF76)."""
    return send_user_email(
        user,
        'password_reset',
        _('Crie uma nova senha no Finanpy'),
        {
            'action_url': action_url,
            'valid_minutes': settings.PASSWORD_RESET_TIMEOUT // 60,
        },
        request=request,
    )


def send_password_changed_email(user, request=None):
    """Security alert: the password was changed (RF82)."""
    return send_user_email(
        user,
        'password_changed',
        _('Sua senha do Finanpy foi alterada'),
        {
            'when': timezone.now(),
            'action_url': absolute_url(reverse('password_reset'), request),
        },
        request=request,
    )


def send_email_change_email(user, request=None):
    """Send the confirmation link of the new address (RF79)."""
    path = reverse(
        'email_change_confirm',
        kwargs={'token': email_change_token.make_link_token(user)},
    )
    return send_user_email(
        user,
        'email_change',
        _('Confirme seu novo e-mail no Finanpy'),
        {
            'action_url': absolute_url(path, request),
            'new_email': user.pending_email,
            'valid_days': EMAIL_CHANGE_TIMEOUT // 86400,
        },
        request=request,
        to=[user.pending_email],
    )


def send_email_changed_email(user, old_email, request=None):
    """Security alert to the old address, with the new one masked (RF82)."""
    return send_user_email(
        user,
        'email_changed',
        _('O e-mail da sua conta no Finanpy foi alterado'),
        {
            'when': timezone.now(),
            'masked_email': mask_email(user.email),
            'action_url': absolute_url(reverse('password_reset'), request),
        },
        request=request,
        to=[old_email],
    )


def send_account_deleted_email(user, email, preferences, request=None):
    """Confirm the account deletion (RF86).

    The user no longer exists, so the address and the profile preferences
    are read before the deletion and passed in.
    """
    return send_user_email(
        user,
        'account_deleted',
        _('Sua conta no Finanpy foi excluída'),
        {'when': timezone.now()},
        request=request,
        to=[email],
        preferences=preferences,
    )
