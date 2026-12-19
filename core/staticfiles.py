from django.contrib.staticfiles.apps import StaticFilesConfig


class FinanpyStaticFilesConfig(StaticFilesConfig):
    """staticfiles without the Tailwind source (static/src, PRD RNF23).

    static/src/app.css is the input of the Tailwind CLI (`@import
    'tailwindcss'`, `@apply`), not a file for browsers: collectstatic
    skips it, so the manifest storage does not try to resolve its
    imports. Only the compiled static/css/app.css is published.

    It lives outside core/apps.py on purpose: Django would take an
    AppConfig found there as the config of the core app itself.
    """

    ignore_patterns = [*StaticFilesConfig.ignore_patterns, 'src']
