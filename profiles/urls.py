from django.urls import path

from .views import (
    BalanceVisibilityToggleView,
    LanguageUpdateView,
    ProfileUpdateView,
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
]
