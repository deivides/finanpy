import math
from datetime import date, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import (
    url_has_allowed_host_and_scheme,
    urlsafe_base64_decode,
)
from django.utils.translation import (
    get_language,
    get_supported_language_variant,
    ngettext,
)
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import CreateView, FormView

from core import ratelimit
from profiles.models import Profile
from profiles.views import set_language_cookie

from .emails import (
    send_account_deleted_email,
    send_email_change_email,
    send_email_changed_email,
    send_password_changed_email,
    send_verification_email,
    send_welcome_email,
    user_preferences,
)
from .export import build_export
from .forms import (
    EmailChangeForm,
    LoginForm,
    SignUpForm,
    TermsAcceptForm,
    UserDeleteForm,
    UserPasswordChangeForm,
    UserPasswordResetForm,
    UserSetPasswordForm,
)
from .models import User
from .tokens import (
    EXPIRED,
    VALID,
    email_change_token,
    email_verification_token,
)

# Minimum interval between two confirmation links (PRD RF63).
VERIFICATION_RESEND_INTERVAL = timedelta(minutes=2)

# Sending limits (PRD RF81).
SIGNUP_IP_LIMIT = 5
SIGNUP_IP_WINDOW = 60 * 60
RESET_EMAIL_LIMIT = 1
RESET_EMAIL_WINDOW = 2 * 60
RESET_IP_LIMIT = 10
RESET_IP_WINDOW = 60 * 60
EMAIL_CHANGE_INTERVAL = timedelta(minutes=2)

RATE_LIMITED_MESSAGE = _(
    'Muitas tentativas em pouco tempo. Tente novamente em alguns minutos.'
)


def redirect_to_safe_next(request, url, fallback):
    """Redirect to `url` when it is a safe URL of this site."""
    if url and url_has_allowed_host_and_scheme(
        url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(url)
    return redirect(fallback)


def mark_email_verified(user, request):
    """Confirm the e-mail and welcome the user, once (RF64-RF65).

    The conditional update makes the transition (and the welcome e-mail)
    happen a single time even with two requests at once.
    """
    now = timezone.now()
    confirmed = User.objects.filter(
        pk=user.pk, email_verified=False,
    ).update(email_verified=True, email_verified_at=now, updated_at=now)
    if confirmed:
        user.email_verified = True
        user.email_verified_at = now
        send_welcome_email(user, request)
    return bool(confirmed)


def send_verification_link(user, request):
    """Send the confirmation link and record when, if it was sent."""
    sent = send_verification_email(user, request)
    if sent:
        user.verification_sent_at = timezone.now()
        user.save(update_fields=['verification_sent_at', 'updated_at'])
    return sent


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = 'users/signup.html'
    success_url = reverse_lazy('dashboard')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        # Every sign up attempt counts, so the "e-mail already exists"
        # answer cannot be used to list who has an account (RF81, R31).
        self.object = None
        if not ratelimit.allow(
            'signup-ip', ratelimit.client_ip(request),
            SIGNUP_IP_LIMIT, SIGNUP_IP_WINDOW,
        ):
            return self.render_to_response(
                self.get_context_data(rate_limited=True),
            )
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        # The profile (created by the signal) starts in the language the
        # visitor was using: cookie or Accept-Language (PRD RF40).
        Profile.objects.filter(user=self.object).update(
            language=get_supported_language_variant(get_language()),
        )
        login(self.request, self.object)
        # A failure to send never undoes the sign up (PRD RF62, RF66).
        if not send_verification_link(self.object, self.request):
            messages.warning(
                self.request,
                _(
                    'Não conseguimos enviar o e-mail de confirmação. '
                    "Use 'Reenviar link'."
                ),
            )
        return response


class UserLoginView(LoginView):
    authentication_form = LoginForm
    template_name = 'users/login.html'
    redirect_authenticated_user = True


# Logout uses the native django.contrib.auth.views.LogoutView (POST only),
# wired directly in users/urls.py. No subclass is needed.


class EmailVerifyView(View):
    """Confirm the e-mail by the link, with or without login (PRD RF64).

    The welcome e-mail goes only on the transition to confirmed (RF65):
    the conditional update makes it happen once even with two clicks at
    the same time. An invalid, expired or used link renders a page that
    explains why.
    """

    http_method_names = ['get']

    def get(self, request, uidb64, token):
        user = self.get_user(uidb64)
        status = email_verification_token.get_status(user, token)
        if status != VALID:
            if user is not None and user.email_verified:
                reason = 'used'
            elif status == EXPIRED:
                reason = 'expired'
            else:
                reason = 'invalid'
            return render(
                request,
                'users/verify_email_invalid.html',
                {'reason': reason},
            )

        mark_email_verified(user, request)
        messages.success(
            request, _('E-mail confirmado. Boas-vindas ao Finanpy!'),
        )
        if request.user.is_authenticated:
            return redirect('dashboard')
        return redirect('login')

    @staticmethod
    def get_user(uidb64):
        try:
            pk = force_str(urlsafe_base64_decode(uidb64))
            return User.objects.get(pk=pk)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return None


class EmailVerificationResendView(LoginRequiredMixin, View):
    """Send a new confirmation link, at most once every 2 minutes (RF63).

    Only for the logged-in user and only to their own e-mail; goes back to
    the POST `next` when it is a safe URL of this site.
    """

    http_method_names = ['post']

    def post(self, request):
        user = request.user
        if user.email_verified:
            messages.info(request, _('Seu e-mail já está confirmado.'))
            return self.redirect_back()

        if user.verification_sent_at is not None:
            wait = (
                user.verification_sent_at
                + VERIFICATION_RESEND_INTERVAL
                - timezone.now()
            )
            seconds = math.ceil(wait.total_seconds())
            if seconds > 0:
                messages.warning(
                    request,
                    ngettext(
                        'Acabamos de enviar um link. Aguarde %(seconds)d '
                        'segundo para pedir outro.',
                        'Acabamos de enviar um link. Aguarde %(seconds)d '
                        'segundos para pedir outro.',
                        seconds,
                    ) % {'seconds': seconds},
                )
                return self.redirect_back()

        if send_verification_link(user, request):
            messages.success(
                request,
                _('Enviamos um novo link de confirmação para %(email)s.')
                % {'email': user.email},
            )
        else:
            messages.error(
                request,
                _(
                    'Não conseguimos enviar o e-mail de confirmação. '
                    'Tente novamente em alguns minutos.'
                ),
            )
        return self.redirect_back()

    def redirect_back(self):
        next_url = self.request.POST.get('next', '')
        if url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ):
            return redirect(next_url)
        return redirect('dashboard')


# Password reset (PRD RF76-RF77, RF81) ------------------------------------


class UserPasswordResetView(PasswordResetView):
    """E-mail form of the password reset.

    The answer is always the same page, with or without an account for the
    e-mail (RF76). Limits (RF81): 1 request every 2 minutes per e-mail
    (the extra ones get the same answer, without a new e-mail) and 10 per
    hour per IP (refused with the "try again" notice).
    """

    form_class = UserPasswordResetForm
    template_name = 'users/password_reset_form.html'
    success_url = reverse_lazy('password_reset_done')

    def form_valid(self, form):
        if not ratelimit.allow(
            'reset-ip', ratelimit.client_ip(self.request),
            RESET_IP_LIMIT, RESET_IP_WINDOW,
        ):
            return self.render_to_response(
                self.get_context_data(form=form, rate_limited=True),
            )
        if not ratelimit.allow(
            'reset-email', form.cleaned_data['email'],
            RESET_EMAIL_LIMIT, RESET_EMAIL_WINDOW,
        ):
            return redirect(self.success_url)
        return super().form_valid(form)


class UserPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'users/password_reset_done.html'


class UserPasswordResetConfirmView(PasswordResetConfirmView):
    """New password from the link (RF77).

    The native token is valid for PASSWORD_RESET_TIMEOUT (1 hour) and stops
    working once the password changes (single use). Saving the password
    ends the sessions of other devices (their session hash no longer
    matches), keeps the current one when the user is logged in, confirms
    the e-mail (the link proves it is theirs, with the welcome e-mail if it
    was not confirmed yet), sends the security alert and goes to the login.
    """

    form_class = UserSetPasswordForm
    template_name = 'users/password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')

    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.user
        if self.request.user.is_authenticated and (
            self.request.user.pk == user.pk
        ):
            update_session_auth_hash(self.request, user)
        mark_email_verified(user, self.request)
        send_password_changed_email(user, self.request)
        messages.success(
            self.request, _('Senha alterada. Entre com a nova senha.'),
        )
        return response


class PasswordResetCompleteView(View):
    """`reset/done/`: goes to the login, where the message shows (RF77)."""

    def get(self, request):
        return redirect('login')


# Password and e-mail change (RF78-RF79) -----------------------------------


class UserPasswordChangeView(PasswordChangeView):
    """Password change in the profile (RF78).

    The native view keeps the current session (update_session_auth_hash);
    the other sessions end because their hash no longer matches.
    """

    form_class = UserPasswordChangeForm
    template_name = 'users/password_change_form.html'
    success_url = reverse_lazy('profile')

    def form_valid(self, form):
        response = super().form_valid(form)
        send_password_changed_email(form.user, self.request)
        messages.success(self.request, _('Senha alterada com sucesso.'))
        return response


class EmailChangeView(LoginRequiredMixin, FormView):
    """Ask to change the e-mail (RF79).

    The new address goes to `pending_email` and gets the confirmation link;
    until then the login keeps the old e-mail. A new request replaces the
    previous one (the old link stops working). At most 1 request every
    2 minutes per user (RF81).
    """

    form_class = EmailChangeForm
    template_name = 'users/email_change_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        if user.email_change_sent_at is not None and (
            timezone.now() - user.email_change_sent_at < EMAIL_CHANGE_INTERVAL
        ):
            return self.render_to_response(
                self.get_context_data(form=form, rate_limited=True),
            )
        user.pending_email = form.cleaned_data['new_email']
        user.save(update_fields=['pending_email', 'updated_at'])
        if send_email_change_email(user, self.request):
            user.email_change_sent_at = timezone.now()
            user.save(update_fields=['email_change_sent_at', 'updated_at'])
            messages.success(
                self.request,
                _(
                    'Enviamos um link de confirmação para %(email)s. O e-mail '
                    'só muda depois que você abrir o link.'
                ) % {'email': user.pending_email},
            )
        else:
            messages.error(
                self.request,
                _(
                    'Não conseguimos enviar o e-mail de confirmação. Tente '
                    'novamente em alguns minutos.'
                ),
            )
        return redirect('profile')


class EmailChangeConfirmView(View):
    """Confirm the new address by the link, with or without login (RF79).

    Uniqueness is checked again; the e-mail changes already confirmed and
    the old address gets the security alert (RF82). An invalid, expired or
    used link renders a page that explains why.
    """

    http_method_names = ['get']

    def get(self, request, token):
        user, status = email_change_token.parse_link_token(token, User)
        if status != VALID:
            reason = 'expired' if status == EXPIRED else 'invalid'
            return self.render_invalid(reason)

        new_email = user.pending_email
        if User.objects.filter(email__iexact=new_email).exists():
            User.objects.filter(pk=user.pk).update(pending_email='')
            return self.render_invalid('taken')

        old_email = user.email
        was_verified = user.email_verified
        now = timezone.now()
        user.email = new_email
        user.pending_email = ''
        user.email_verified = True
        if not was_verified:
            user.email_verified_at = now
        try:
            with transaction.atomic():
                user.save(update_fields=[
                    'email', 'pending_email', 'email_verified',
                    'email_verified_at', 'updated_at',
                ])
        except IntegrityError:
            return self.render_invalid('taken')

        if not was_verified:
            send_welcome_email(user, request)
        send_email_changed_email(user, old_email, request)
        messages.success(
            request,
            _('E-mail alterado para %(email)s.') % {'email': new_email},
        )
        if request.user.is_authenticated:
            return redirect('profile')
        return redirect('login')

    def render_invalid(self, reason):
        return render(
            self.request,
            'users/email_change_invalid.html',
            {'reason': reason},
        )


class EmailChangeCancelView(LoginRequiredMixin, View):
    """Cancel the pending e-mail change (POST only, RF79)."""

    http_method_names = ['post']

    def post(self, request):
        user = request.user
        if user.pending_email:
            user.pending_email = ''
            user.save(update_fields=['pending_email', 'updated_at'])
            messages.success(request, _('Troca de e-mail cancelada.'))
        return redirect('profile')


# Terms of use (RF84) -----------------------------------------------------


class TermsAcceptView(LoginRequiredMixin, FormView):
    """"Atualizamos nossos termos": accept the current version (RF84).

    Records `terms_version` and `terms_accepted_at` and goes back to the
    safe `next` page or to the dashboard.
    """

    form_class = TermsAcceptForm
    template_name = 'legal/terms_accept.html'

    def dispatch(self, request, *args, **kwargs):
        if (
            request.user.is_authenticated
            and request.user.terms_version == settings.TERMS_VERSION
        ):
            return self.redirect_next()
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['next'] = self.get_next()
        context['terms_date'] = date.fromisoformat(settings.TERMS_VERSION)
        return context

    def get_next(self):
        return self.request.POST.get('next') or self.request.GET.get(
            'next', '',
        )

    def redirect_next(self):
        return redirect_to_safe_next(
            self.request, self.get_next(), 'dashboard',
        )

    def form_valid(self, form):
        user = self.request.user
        user.terms_version = settings.TERMS_VERSION
        user.terms_accepted_at = timezone.now()
        user.save(update_fields=[
            'terms_version', 'terms_accepted_at', 'updated_at',
        ])
        messages.success(self.request, _('Obrigado! Termos aceitos.'))
        return self.redirect_next()


# Data export and account deletion (RF85-RF86) -----------------------------


class DataExportView(LoginRequiredMixin, View):
    """Download the ZIP with the user's data, built on the fly (POST, RF85)."""

    http_method_names = ['post']

    def post(self, request):
        filename = f'finanpy-dados-{timezone.localdate():%Y-%m-%d}.zip'
        return HttpResponse(
            build_export(request.user),
            content_type='application/zip',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
            },
        )


class UserDeleteView(LoginRequiredMixin, FormView):
    """Delete the account and every piece of the user's data (RF86).

    Requires the current password. Team members (`is_staff`) are deleted
    in the admin. The e-mail data is read before the deletion; then the
    session ends and the home shows the message.
    """

    form_class = UserDeleteForm
    template_name = 'users/user_confirm_delete.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            messages.error(
                request,
                _(
                    'Contas da equipe não podem ser excluídas por aqui. A '
                    'exclusão é feita no admin.'
                ),
            )
            return redirect('profile')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        email = user.email
        preferences = user_preferences(user)
        with transaction.atomic():
            user.delete()
        logout(self.request)
        send_account_deleted_email(user, email, preferences, self.request)
        messages.success(self.request, _('Sua conta foi excluída.'))
        # The home (now as a visitor) keeps the language of the profile.
        return set_language_cookie(redirect('home'), preferences[0])
