import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from core import ratelimit

logger = logging.getLogger(__name__)

# Brute force protection (PRD RF80): 5 wrong attempts for the same e-mail
# or 20 from the same IP in 15 minutes block new attempts for 15 minutes.
LOGIN_WINDOW = 15 * 60
LOGIN_EMAIL_LIMIT = 5
LOGIN_IP_LIMIT = 20
EMAIL_SCOPE = 'login-email'
IP_SCOPE = 'login-ip'


def is_login_blocked(email, ip):
    return ratelimit.is_limited(EMAIL_SCOPE, email, LOGIN_EMAIL_LIMIT) or (
        bool(ip) and ratelimit.is_limited(IP_SCOPE, ip, LOGIN_IP_LIMIT)
    )


class EmailBackend(ModelBackend):
    """ModelBackend (login by e-mail) with the attempt block of RF80.

    Being the authentication backend, it covers the site and the admin.
    A blocked attempt is refused without checking the password, the same
    way for registered and unknown e-mails, is logged with e-mail and IP and
    sets `request.login_blocked`, which the login forms turn into the block
    message. A wrong attempt counts for the e-mail and the IP; a right one
    clears the e-mail counter.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get(get_user_model().USERNAME_FIELD)
        if username is None or password is None:
            return None
        email = str(username).strip().lower()
        ip = ratelimit.client_ip(request)

        if is_login_blocked(email, ip):
            if request is not None:
                request.login_blocked = True
            logger.warning(
                'Login refused after too many attempts: email=%s ip=%s',
                email, ip or '-',
            )
            return None

        user = super().authenticate(
            request, username=email, password=password, **kwargs,
        )
        if user is None:
            ratelimit.hit(
                EMAIL_SCOPE, email, LOGIN_WINDOW, limit=LOGIN_EMAIL_LIMIT,
            )
            if ip:
                ratelimit.hit(IP_SCOPE, ip, LOGIN_WINDOW, limit=LOGIN_IP_LIMIT)
        else:
            ratelimit.reset(EMAIL_SCOPE, email)
        return user
