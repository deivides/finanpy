import warnings

from django.test.runner import DiscoverRunner
from django.test.utils import override_settings

TEST_STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}


class FinanpyTestRunner(DiscoverRunner):
    """Test runner that uses the plain static files storage.

    Production uses whitenoise's CompressedManifestStaticFilesStorage
    (PRD RNF20), whose manifest only exists after collectstatic. The tests
    do not run collectstatic, so `{% static %}` would fail with DEBUG=False
    (as in the tests); the Django documentation recommends a plain storage
    while testing.
    """

    def setup_test_environment(self, **kwargs):
        super().setup_test_environment(**kwargs)
        # Without collectstatic there is no STATIC_ROOT, and whitenoise
        # warns about it each time a test client loads the middleware.
        warnings.filterwarnings(
            'ignore', message='No directory at', category=UserWarning,
        )
        self._storages_override = override_settings(STORAGES=TEST_STORAGES)
        self._storages_override.enable()
        # With DEBUG=False (production mode) settings.py turns
        # SECURE_SSL_REDIRECT on; the test client talks to Django directly,
        # with no Caddy in front sending X-Forwarded-Proto, so every request
        # would 301. BEHIND_PROXY is likewise an environment toggle (the
        # production compose sets it to True). The suite must also pass
        # inside the production image, so both are normalized here; tests
        # that exercise the proxy behavior override BEHIND_PROXY themselves.
        self._env_overrides = override_settings(
            SECURE_SSL_REDIRECT=False,
            BEHIND_PROXY=False,
        )
        self._env_overrides.enable()

    def teardown_test_environment(self, **kwargs):
        self._env_overrides.disable()
        self._storages_override.disable()
        super().teardown_test_environment(**kwargs)
