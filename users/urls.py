from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    DataExportView,
    EmailChangeCancelView,
    EmailChangeConfirmView,
    EmailChangeView,
    EmailVerificationResendView,
    EmailVerifyView,
    PasswordResetCompleteView,
    SignUpView,
    TermsAcceptView,
    UserDeleteView,
    UserLoginView,
    UserPasswordChangeView,
    UserPasswordResetConfirmView,
    UserPasswordResetDoneView,
    UserPasswordResetView,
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
    path(
        'password-reset/',
        UserPasswordResetView.as_view(),
        name='password_reset',
    ),
    path(
        'password-reset/done/',
        UserPasswordResetDoneView.as_view(),
        name='password_reset_done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        UserPasswordResetConfirmView.as_view(),
        name='password_reset_confirm',
    ),
    path(
        'reset/done/',
        PasswordResetCompleteView.as_view(),
        name='password_reset_complete',
    ),
    path(
        'profile/password/',
        UserPasswordChangeView.as_view(),
        name='password_change',
    ),
    path('profile/email/', EmailChangeView.as_view(), name='email_change'),
    path(
        'profile/email/confirm/<token>/',
        EmailChangeConfirmView.as_view(),
        name='email_change_confirm',
    ),
    path(
        'profile/email/cancel/',
        EmailChangeCancelView.as_view(),
        name='email_change_cancel',
    ),
    path('profile/export/', DataExportView.as_view(), name='data_export'),
    path('profile/delete/', UserDeleteView.as_view(), name='user_delete'),
    path('terms/accept/', TermsAcceptView.as_view(), name='terms_accept'),
]
