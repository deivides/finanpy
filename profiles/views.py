from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from .forms import ProfileForm, UserNameForm
from .models import Profile


class ProfileUpdateView(LoginRequiredMixin, View):
    template_name = 'profiles/profile_form.html'
    success_message = 'Perfil atualizado com sucesso.'

    def get_profile(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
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
            profile_form.save()
            messages.success(request, self.success_message)
            return redirect('profile')
        return self.render_forms(user_form, profile_form)


class BalanceVisibilityToggleView(LoginRequiredMixin, View):
    """Show or hide the account balances (POST only).

    Flips `Profile.hide_balances` and returns to the page in `next`, when it
    is a safe URL of this site, or to the dashboard otherwise.
    """

    http_method_names = ['post']

    def post(self, request, *args, **kwargs):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        profile.hide_balances = not profile.hide_balances
        profile.save(update_fields=['hide_balances', 'updated_at'])
        next_url = request.POST.get('next', '')
        if url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect('dashboard')
