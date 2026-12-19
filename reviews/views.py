from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.generic import DeleteView, UpdateView

from profiles.models import Profile
from profiles.views import redirect_to_next

from .eligibility import SNOOZE_DAYS
from .forms import ReviewForm
from .models import Review, ReviewStatus


class ReviewView(LoginRequiredMixin, UpdateView):
    """Create or edit the user's own review at /review/ (PRD RF71-RF72).

    There is no pk in the URL: the object is the review of the logged-in
    user, or None (the form creates one). Saving always sends the review
    back to moderation. Without a confirmed e-mail the page shows the
    notice and no form, and a POST changes nothing.
    """

    model = Review
    form_class = ReviewForm
    template_name = 'reviews/review_form.html'
    success_url = reverse_lazy('review')
    success_message = _(
        'Obrigado pela sua avaliação! Ela será analisada antes de aparecer '
        'no site.'
    )

    def get_object(self, queryset=None):
        return Review.objects.filter(user=self.request.user).first()

    def get(self, request, *args, **kwargs):
        if not request.user.email_verified:
            return self.render_unverified()
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if not request.user.email_verified:
            return self.render_unverified()
        return super().post(request, *args, **kwargs)

    def render_unverified(self):
        self.object = None
        return self.render_to_response({'email_unverified': True})

    def form_valid(self, form):
        form.instance.user = self.request.user
        form.instance.status = ReviewStatus.PENDING
        form.instance.moderated_at = None
        response = super().form_valid(form)
        messages.success(self.request, self.success_message)
        return response


class ReviewDeleteView(LoginRequiredMixin, DeleteView):
    """Delete the user's own review, after a confirmation page (RF72)."""

    model = Review
    template_name = 'reviews/review_confirm_delete.html'
    success_url = reverse_lazy('dashboard')

    def get_object(self, queryset=None):
        return get_object_or_404(Review, user=self.request.user)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, _('Avaliação excluída com sucesso.'))
        return response


class ReviewPromptUpdateView(LoginRequiredMixin, View):
    """Actions of the dashboard review card (POST only, PRD RF69).

    - `snooze` ("Agora não") hides the card for SNOOZE_DAYS days.
    - `dismiss` ("Não perguntar mais") turns off the card and the request
      e-mail for good.

    Both return to a safe `next` URL with a message; an unknown action
    changes nothing.
    """

    http_method_names = ['post']
    messages_by_action = {
        'snooze': _('Tudo bem! Vamos perguntar de novo daqui a 30 dias.'),
        'dismiss': _('Combinado, não vamos mais pedir sua avaliação.'),
    }

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action', '')
        if action not in self.messages_by_action:
            return redirect_to_next(request)
        profile = Profile.objects.get_or_create(user=request.user)[0]
        if action == 'snooze':
            profile.review_prompt_snoozed_until = (
                timezone.localdate() + timedelta(days=SNOOZE_DAYS)
            )
        else:
            profile.review_prompt_dismissed = True
        profile.save(update_fields=[
            'review_prompt_snoozed_until', 'review_prompt_dismissed',
            'updated_at',
        ])
        messages.success(request, self.messages_by_action[action])
        return redirect_to_next(request)
