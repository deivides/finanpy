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

    def teardown_test_environment(self, **kwargs):
        self._storages_override.disable()
        super().teardown_test_environment(**kwargs)
