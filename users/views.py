import math
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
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
from django.views.generic import CreateView

from profiles.models import Profile

from .emails import send_verification_email, send_welcome_email
from .forms import LoginForm, SignUpForm
from .models import User
from .tokens import EXPIRED, VALID, email_verification_token

# Minimum interval between two confirmation links (PRD RF63).
VERIFICATION_RESEND_INTERVAL = timedelta(minutes=2)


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

        now = timezone.now()
        confirmed = User.objects.filter(
            pk=user.pk, email_verified=False,
        ).update(email_verified=True, email_verified_at=now, updated_at=now)
        if confirmed:
            user.email_verified = True
            user.email_verified_at = now
            send_welcome_email(user, request)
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
