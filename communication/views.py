from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from communication.forms import CommunicationForm
from communication.models import Communication
from users.mixins import UserAccessMixin, OwnerOrManagerMixin, ReadOnlyForManagerMixin


class CommunicationListView(UserAccessMixin, ListView):
    model = Communication
    template_name = "communication_list.html"


@method_decorator(cache_page(60 * 15), name="dispatch")
class CommunicationDetailView(UserAccessMixin, DetailView):
    model = Communication
    template_name = "communication_detail.html"


class CommunicationCreateView(UserAccessMixin, CreateView):
    model = Communication
    form_class = CommunicationForm
    template_name = "communication_form.html"
    success_url = reverse_lazy("communication:communication_list")

    def form_valid(self, form):
        communication = form.save()
        communication.owner = self.request.user
        return super().form_valid(form)


class CommunicationUpdateView(OwnerOrManagerMixin, ReadOnlyForManagerMixin, UpdateView):
    model = Communication
    form_class = CommunicationForm
    template_name = "communication_form.html"
    success_url = reverse_lazy("communication:communication_list")


class CommunicationDeleteView(OwnerOrManagerMixin, ReadOnlyForManagerMixin, DeleteView):
    model = Communication
    template_name = "communication_confirm_delete.html"
    success_url = reverse_lazy("communication:communication_list")
