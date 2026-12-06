from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import RestrictedError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from core.views import (
    BalanceVisibilityMixin,
    UserFormKwargsMixin,
    UserQuerySetMixin,
)

from .forms import AccountForm
from .models import Account

MAIN_ACCOUNT_DELETE_MESSAGE = _(
    'Esta é a conta principal. Marque outra conta como principal antes de '
    'excluí-la.'
)
ACCOUNT_WITH_TRANSFERS_DELETE_MESSAGE = _(
    'Esta conta possui transferências e não pode ser excluída. Exclua as '
    'transferências antes.'
)


class AccountListView(
    LoginRequiredMixin, UserQuerySetMixin, BalanceVisibilityMixin, ListView
):
    model = Account
    template_name = 'accounts/account_list.html'
    context_object_name = 'accounts'


class AccountCreateView(
    LoginRequiredMixin, UserFormKwargsMixin, SuccessMessageMixin, CreateView
):
    model = Account
    form_class = AccountForm
    template_name = 'accounts/account_form.html'
    success_url = reverse_lazy('account_list')
    success_message = _('Conta criada com sucesso.')

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class AccountUpdateView(
    LoginRequiredMixin,
    UserQuerySetMixin,
    UserFormKwargsMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Account
    form_class = AccountForm
    template_name = 'accounts/account_form.html'
    success_url = reverse_lazy('account_list')
    success_message = _('Conta atualizada com sucesso.')


class AccountDeleteView(LoginRequiredMixin, UserQuerySetMixin, DeleteView):
    model = Account
    template_name = 'accounts/account_confirm_delete.html'
    success_url = reverse_lazy('account_list')

    def is_locked_main(self, account):
        # The main account can only go when it is the user's last account;
        # otherwise the user would be left without a main account.
        return (
            account.is_main
            and Account.objects.filter(user=account.user)
            .exclude(pk=account.pk)
            .exists()
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['locked_main'] = self.is_locked_main(self.object)
        return context

    def form_valid(self, form):
        if self.is_locked_main(self.object):
            messages.error(self.request, MAIN_ACCOUNT_DELETE_MESSAGE)
            return redirect('account_list')
        # Transfer.from_account/to_account use on_delete=RESTRICT: deleting
        # an account must not silently change the balance of the other
        # account of a transfer.
        try:
            response = super().form_valid(form)
        except RestrictedError:
            messages.error(self.request, ACCOUNT_WITH_TRANSFERS_DELETE_MESSAGE)
            return redirect('account_list')
        messages.success(self.request, _('Conta excluída com sucesso.'))
        return response
