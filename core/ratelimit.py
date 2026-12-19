"""Attempt limits on top of Django's cache framework (PRD RNF28).

The cache is the DatabaseCache (table `finanpy_cache`), shared by every
worker. Each counter lives under a key made of a scope ('login-email',
'reset-ip'...) and a hashed identifier (e-mail, IP or user id), and keeps
the moment its window ends inside the cached value: `cache.incr()` would
reset the timeout, so the window is never taken from the cache expiry.
"""
import hashlib
import math
import time

from django.conf import settings
from django.core.cache import cache

KEY_PREFIX = 'ratelimit'


def _now():
    """Current time in seconds (patched by the tests to move in time)."""
    return time.time()


def client_ip(request):
    """IP of the client that made `request`.

    `REMOTE_ADDR`, or the last IP of `X-Forwarded-For` (the one appended by
    the reverse proxy) only when BEHIND_PROXY is True: without a proxy the
    header comes from the client and could be forged to dodge the limits.
    """
    if request is None:
        return ''
    if settings.BEHIND_PROXY:
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
        ips = [ip.strip() for ip in forwarded.split(',') if ip.strip()]
        if ips:
            return ips[-1]
    return request.META.get('REMOTE_ADDR', '')


def _key(scope, identifier):
    digest = hashlib.sha256(str(identifier).encode()).hexdigest()
    return f'{KEY_PREFIX}:{scope}:{digest}'


def _current(key):
    data = cache.get(key)
    if data is None or data['reset_at'] <= _now():
        return None
    return data


def count(scope, identifier):
    """Number of hits of `identifier` in the current window."""
    data = _current(_key(scope, identifier))
    return data['count'] if data else 0


def is_limited(scope, identifier, limit):
    """True when `identifier` already reached `limit` hits in the window."""
    return count(scope, identifier) >= limit


def hit(scope, identifier, window, limit=None):
    """Count one hit and return the new total.

    The window starts at the first hit. When `limit` is given and the hit
    reaches it, the window starts again, so the block lasts the whole
    window from that moment (PRD RF80: refused "por 15 minutos").
    """
    key = _key(scope, identifier)
    now = _now()
    data = _current(key) or {'count': 0, 'reset_at': now + window}
    data['count'] += 1
    if limit is not None and data['count'] == limit:
        data['reset_at'] = now + window
    timeout = max(1, math.ceil(data['reset_at'] - now))
    cache.set(key, data, timeout=timeout)
    return data['count']


def allow(scope, identifier, limit, window):
    """Count the hit and return True, or return False over the limit."""
    if is_limited(scope, identifier, limit):
        return False
    hit(scope, identifier, window)
    return True


def reset(scope, identifier):
    """Clear the counter of `identifier`."""
    cache.delete(_key(scope, identifier))
