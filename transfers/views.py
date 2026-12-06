from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from core.views import UserFormKwargsMixin, UserQuerySetMixin

from .forms import TransferForm
from .models import Transfer


class TransferListView(LoginRequiredMixin, UserQuerySetMixin, ListView):
    model = Transfer
    template_name = 'transfers/transfer_list.html'
    context_object_name = 'transfers'
    paginate_by = 20

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related('from_account', 'to_account')
        )


class TransferCreateView(
    LoginRequiredMixin, UserFormKwargsMixin, SuccessMessageMixin, CreateView
):
    model = Transfer
    form_class = TransferForm
    template_name = 'transfers/transfer_form.html'
    success_url = reverse_lazy('transfer_list')
    success_message = _('Transferência realizada com sucesso.')

    def get_initial(self):
        # The account list links to ?from_account=<pk>; the form only
        # accepts the user's own accounts, so any other pk is rejected.
        initial = super().get_initial()
        from_account = self.request.GET.get('from_account', '')
        if from_account.isdigit():
            initial['from_account'] = int(from_account)
        return initial

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class TransferUpdateView(
    LoginRequiredMixin,
    UserQuerySetMixin,
    UserFormKwargsMixin,
    SuccessMessageMixin,
    UpdateView,
):
    model = Transfer
    form_class = TransferForm
    template_name = 'transfers/transfer_form.html'
    success_url = reverse_lazy('transfer_list')
    success_message = _('Transferência atualizada com sucesso.')


class TransferDeleteView(LoginRequiredMixin, UserQuerySetMixin, DeleteView):
    model = Transfer
    template_name = 'transfers/transfer_confirm_delete.html'
    success_url = reverse_lazy('transfer_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request, _('Transferência excluída com sucesso.')
        )
        return response
