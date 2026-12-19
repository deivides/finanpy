from datetime import timedelta

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.crypto import constant_time_compare
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    base36_to_int,
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)

# The confirmation link is valid for 3 days (PRD RF62).
EMAIL_VERIFICATION_TIMEOUT = int(timedelta(days=3).total_seconds())
# The e-mail change link is valid for 3 days as well (RF79).
EMAIL_CHANGE_TIMEOUT = int(timedelta(days=3).total_seconds())

VALID = 'valid'
EXPIRED = 'expired'
INVALID = 'invalid'


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Token of the e-mail confirmation link (PRD RF62).

    The hash includes `email_verified`, so the token stops working as soon
    as the e-mail is confirmed (single use), and the e-mail, so it does not
    confirm an address the user no longer has. The validity is its own
    (3 days), not PASSWORD_RESET_TIMEOUT.
    """

    key_salt = 'users.tokens.EmailVerificationTokenGenerator'
    timeout = EMAIL_VERIFICATION_TIMEOUT

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{user.email}{user.email_verified}{timestamp}'

    def get_status(self, user, token):
        """Return VALID, EXPIRED (right signature, too old) or INVALID."""
        if not (user and token):
            return INVALID
        try:
            ts_b36, _hash = token.split('-')
            ts = base36_to_int(ts_b36)
        except ValueError:
            return INVALID
        for secret in [self.secret, *self.secret_fallbacks]:
            if constant_time_compare(
                self._make_token_with_timestamp(user, ts, secret), token,
            ):
                break
        else:
            return INVALID
        if self._num_seconds(self._now()) - ts > self.timeout:
            return EXPIRED
        return VALID

    def check_token(self, user, token):
        return self.get_status(user, token) == VALID


class EmailChangeTokenGenerator(EmailVerificationTokenGenerator):
    """Token of the e-mail change link sent to the new address (RF79).

    The hash includes `pending_email` and the password hash, so the link
    stops working when the change is confirmed, cancelled or replaced by
    another request (single use) and when the password changes. The URL
    has a single `<token>`, so `make_link_token()` puts the user id in it.
    """

    key_salt = 'users.tokens.EmailChangeTokenGenerator'
    timeout = EMAIL_CHANGE_TIMEOUT

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{user.pending_email}{user.password}{timestamp}'

    def make_link_token(self, user):
        """`<uidb64>.<token>`, the value of the link's `<token>`."""
        uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
        return f'{uidb64}.{self.make_token(user)}'

    def parse_link_token(self, link_token, user_model):
        """Return (user or None, status) for a `make_link_token()` value."""
        uidb64, _dot, token = link_token.partition('.')
        try:
            pk = force_str(urlsafe_base64_decode(uidb64))
            user = user_model.objects.get(pk=pk)
        except (TypeError, ValueError, OverflowError, user_model.DoesNotExist):
            return None, INVALID
        if not user.pending_email:
            return user, INVALID
        return user, self.get_status(user, token)


email_verification_token = EmailVerificationTokenGenerator()
email_change_token = EmailChangeTokenGenerator()
