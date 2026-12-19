from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    EmailVerificationResendView,
    EmailVerifyView,
    SignUpView,
    UserLoginView,
)

urlpatterns = [
    path('signup/', SignUpView.as_view(), name='signup'),
    path('login/', UserLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path(
        'verify-email/resend/',
        EmailVerificationResendView.as_view(),
        name='verify_email_resend',
    ),
    path(
        'verify-email/<uidb64>/<token>/',
        EmailVerifyView.as_view(),
        name='verify_email',
    ),
]
