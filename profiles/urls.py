from django.urls import path

from .views import (
    BalanceVisibilityToggleView,
    LanguageUpdateView,
    OnboardingUpdateView,
    ProfileUpdateView,
    ThemeUpdateView,
)

urlpatterns = [
    path('profile/', ProfileUpdateView.as_view(), name='profile'),
    path(
        'profile/toggle-balances/',
        BalanceVisibilityToggleView.as_view(),
        name='toggle_balances',
    ),
    path(
        'profile/language/',
        LanguageUpdateView.as_view(),
        name='language_update',
    ),
    path(
        'profile/theme/',
        ThemeUpdateView.as_view(),
        name='theme_update',
    ),
    path(
        'profile/onboarding/',
        OnboardingUpdateView.as_view(),
        name='onboarding_update',
    ),
]
