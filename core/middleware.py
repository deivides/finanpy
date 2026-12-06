import zoneinfo

from django.utils import timezone, translation

from profiles.models import Profile, Theme


class UserPreferencesMiddleware:
    """Activate the language, time zone and theme of the user's profile.

    Placed after AuthenticationMiddleware (it needs `request.user`) and
    after LocaleMiddleware, whose choice (cookie or Accept-Language) still
    applies to visitors and to users without a profile. The time zone
    defines "today" and the current month (`timezone.localdate()`).
    The theme goes to `request.theme`, which base.html writes as
    `<html data-theme>`; visitors and users without a profile get SYSTEM.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        profile = None
        request.theme = Theme.SYSTEM
        if request.user.is_authenticated:
            profile = (
                Profile.objects.filter(user=request.user)
                .only('language', 'timezone', 'theme')
                .first()
            )
        if profile is not None:
            request.theme = profile.theme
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
