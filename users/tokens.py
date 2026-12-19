from datetime import timedelta

from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.crypto import constant_time_compare
from django.utils.http import base36_to_int

# The confirmation link is valid for 3 days (PRD RF62).
EMAIL_VERIFICATION_TIMEOUT = int(timedelta(days=3).total_seconds())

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


email_verification_token = EmailVerificationTokenGenerator()
