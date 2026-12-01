from django.urls import path

from .views import BalanceVisibilityToggleView, ProfileUpdateView

urlpatterns = [
    path('profile/', ProfileUpdateView.as_view(), name='profile'),
    path(
        'profile/toggle-balances/',
        BalanceVisibilityToggleView.as_view(),
        name='toggle_balances',
    ),
]
