import zoneinfo
from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone, translation

from profiles.models import Profile, Theme
from profiles.onboarding import TIP_KEYS

# Routes open without accepting the current terms (PRD RF84): the accept
# page itself, logout, the legal pages, e-mail confirmation, data export
# and account deletion. The language switcher stays usable so the terms
# can be read in the user's language. The health check and robots.txt are
# operation routes and pass too.
TERMS_EXEMPT_URL_NAMES = frozenset({
    'terms_accept',
    'logout',
    'language_update',
    'set_language',
    'terms',
    'privacy',
    'verify_email',
    'verify_email_resend',
    'email_change_confirm',
    'data_export',
    'user_delete',
    # Operation routes (PRD RNF20, RNF25): never redirected.
    'health',
    'robots_txt',
})


class TermsAcceptanceMiddleware:
    """Send users who did not accept the current terms to terms/accept/.

    `User.terms_version` empty (users from before RF84) or different from
    `settings.TERMS_VERSION` leads to the accept page, with the requested
    page in `next` for GET requests. Visitors and the routes in
    TERMS_EXEMPT_URL_NAMES pass through.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if (
            user.is_authenticated
            and user.terms_version != settings.TERMS_VERSION
            and not self.is_exempt(request.path_info)
        ):
            url = reverse('terms_accept')
            if request.method == 'GET':
                url = f'{url}?{urlencode({"next": request.get_full_path()})}'
            return redirect(url)
        return self.get_response(request)

    @staticmethod
    def is_exempt(path):
        try:
            match = resolve(path)
        except Resolver404:
            return True
        return match.url_name in TERMS_EXEMPT_URL_NAMES


class UserPreferencesMiddleware:
    """Activate the language, time zone and theme of the user's profile.

    Placed after AuthenticationMiddleware (it needs `request.user`) and
    after LocaleMiddleware, whose choice (cookie or Accept-Language) still
    applies to visitors and to users without a profile. The time zone
    defines "today" and the current month (`timezone.localdate()`).
    The theme goes to `request.theme`, which base.html writes as
    `<html data-theme>`; visitors and users without a profile get SYSTEM.
    `request.onboarding_active` tells base_app.html whether to show the
    first-access tutorial (PRD RF56) and `request.pending_tips` lists the
    contextual tips not seen yet (RF60), without another query.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        profile = None
        request.theme = Theme.SYSTEM
        request.onboarding_active = False
        request.pending_tips = []
        if request.user.is_authenticated:
            profile = (
                Profile.objects.filter(user=request.user)
                .only(
                    'language', 'timezone', 'theme', 'onboarding_completed',
                    'seen_tips',
                )
                .first()
            )
        if profile is not None:
            request.theme = profile.theme
            request.onboarding_active = not profile.onboarding_completed
            seen = profile.seen_tips or []
            request.pending_tips = [
                key for key in TIP_KEYS if key not in seen
            ]
            translation.activate(profile.language)
            request.LANGUAGE_CODE = translation.get_language()
            try:
                timezone.activate(zoneinfo.ZoneInfo(profile.timezone))
            except (zoneinfo.ZoneInfoNotFoundError, ValueError):
                timezone.deactivate()
        else:
            timezone.deactivate()
        try:
            response = self.get_response(request)
            # LocaleMiddleware only sets this header when it is missing, so
            # setting it here keeps the profile language in it.
            response.headers.setdefault(
                'Content-Language', translation.get_language(),
            )
            return response
        finally:
            # Do not leak this request's language and time zone into the
            # thread's next work (for example, code that runs outside a
            # request, such as tests and management commands).
            translation.deactivate()
            timezone.deactivate()
