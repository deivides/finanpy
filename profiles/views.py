from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext_lazy as _
from django.views import View

from .forms import ProfileForm, UserNameForm
from .models import Profile, Theme
from .onboarding import RECAP_SESSION_KEY, TIP_KEYS

LANGUAGE_CODES = {code for code, _name in settings.LANGUAGES}


def redirect_to_next(request, fallback='dashboard'):
    """Redirect to POST `next` when it is a safe URL of this site."""
    next_url = request.POST.get('next', '')
    if url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback)


def set_language_cookie(response, language):
    """Keep the language after logout, like Django's set_language view."""
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        language,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=settings.LANGUAGE_COOKIE_SECURE,
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response


class ProfileUpdateView(LoginRequiredMixin, View):
    template_name = 'profiles/profile_form.html'
    success_message = _('Perfil atualizado com sucesso.')

    def get_profile(self):
        profile = Profile.objects.get_or_create(user=self.request.user)[0]
        return profile

    def render_forms(self, user_form, profile_form):
        context = {
            'user_form': user_form,
            'profile_form': profile_form,
        }
        return render(self.request, self.template_name, context)

    def get(self, request, *args, **kwargs):
        user_form = UserNameForm(instance=request.user)
        profile_form = ProfileForm(instance=self.get_profile())
        return self.render_forms(user_form, profile_form)

    def post(self, request, *args, **kwargs):
        user_form = UserNameForm(request.POST, instance=request.user)
        profile_form = ProfileForm(request.POST, instance=self.get_profile())
        if all([user_form.is_valid(), profile_form.is_valid()]):
            user_form.save()
            profile = profile_form.save()
            # The message is shown on the next page, which already uses
            # the language just chosen, so write it in that language.
            translation.activate(profile.language)
            messages.success(request, self.success_message)
            return set_language_cookie(redirect('profile'), profile.language)
        return self.render_forms(user_form, profile_form)


class BalanceVisibilityToggleView(LoginRequiredMixin, View):
    """Show or hide the account balances (POST only).

    Flips `Profile.hide_balances` and returns to the page in `next`, when it
    is a safe URL of this site, or to the dashboard otherwise.
    """

    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        profile = Profile.objects.get_or_create(user=request.user)[0]
        profile.hide_balances = not profile.hide_balances
        profile.save(update_fields=['hide_balances', 'updated_at'])
        return redirect_to_next(request)


class LanguageUpdateView(LoginRequiredMixin, View):
    """Change the interface language from the sidebar switcher (POST only).

    Saves `Profile.language` (PRD RF38-RF39), which the
    UserPreferencesMiddleware activates on every request, and the language
    cookie, so pages after logout keep it. An unknown language changes
    nothing. Returns to a safe `next` URL or to the dashboard.
    """

    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        language = request.POST.get('language', '')
        response = redirect_to_next(request)
        if language in LANGUAGE_CODES:
            profile = Profile.objects.get_or_create(user=request.user)[0]
            profile.language = language
            profile.save(update_fields=['language', 'updated_at'])
            set_language_cookie(response, language)
        return response


class ThemeUpdateView(LoginRequiredMixin, View):
    """Change the color theme from the sidebar switcher (POST only).

    Saves `Profile.theme`; an unknown theme changes nothing. Returns to a
    safe `next` URL or to the dashboard.
    """

    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        theme = request.POST.get('theme', '')
        if theme in Theme.values:
            profile = Profile.objects.get_or_create(user=request.user)[0]
            profile.theme = theme
            profile.save(update_fields=['theme', 'updated_at'])
        return redirect_to_next(request)


class OnboardingUpdateView(LoginRequiredMixin, View):
    """Tutorial and contextual tips actions (POST only, PRD RF56-RF61).

    - `complete` ("Concluir") and `skip` ("Pular tutorial") set
      `Profile.onboarding_completed` and return to a safe `next` URL.
    - `restart` ("Refazer tutorial" in the profile) clears it, the bonus
      mission and the tips seen, asks the dashboard to recap the missions
      already done and goes to the dashboard.
    - `bonus` ("Missão bônus") accepts the transfer mission (RF59).
    - `tip` ("Entendi") marks the tip in `tip` as seen; `tips_off` ("Não
      mostrar dicas") marks every tip. No message: they only close a hint.

    An unknown action or tip changes nothing.
    """

    http_method_names = ['post']
    messages_by_action = {
        'complete': _('Tutorial concluído. Bom proveito!'),
        'skip': _(
            'Tutorial encerrado. Você pode refazê-lo quando quiser no seu '
            'perfil.'
        ),
        'restart': _('Tutorial reiniciado.'),
        'bonus': _('Missão bônus iniciada.'),
        'tip': None,
        'tips_off': _(
            'Dicas desativadas. Para vê-las de novo, refaça o tutorial no '
            'seu perfil.'
        ),
    }

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action', '')
        if action not in self.messages_by_action:
            return redirect_to_next(request)
        profile = Profile.objects.get_or_create(user=request.user)[0]
        if action == 'tip':
            tip = request.POST.get('tip', '')
            if tip not in TIP_KEYS:
                return redirect_to_next(request)
            if tip not in profile.seen_tips:
                profile.seen_tips = [*profile.seen_tips, tip]
        elif action == 'tips_off':
            profile.seen_tips = list(TIP_KEYS)
        elif action == 'bonus':
            profile.onboarding_bonus = True
        elif action == 'restart':
            profile.onboarding_completed = False
            profile.onboarding_bonus = False
            profile.seen_tips = []
            request.session[RECAP_SESSION_KEY] = True
        else:
            profile.onboarding_completed = True
            request.session.pop(RECAP_SESSION_KEY, None)
        profile.save(update_fields=[
            'onboarding_completed', 'onboarding_bonus', 'seen_tips',
            'updated_at',
        ])
        message = self.messages_by_action[action]
        if message:
            messages.success(request, message)
        if action == 'restart':
            return redirect('dashboard')
        return redirect_to_next(request)
