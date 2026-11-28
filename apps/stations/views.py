"""Station configuration views with explicit station scoping."""

from __future__ import annotations

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from apps.accounts.models import Role
from apps.accounts.permissions import user_has_role

from .models import Station


class StationListView(LoginRequiredMixin, ListView):
    """List only stations visible to the current account."""

    model = Station
    template_name = "stations/list.html"
    context_object_name = "stations"

    def get_queryset(self):
        if not user_has_role(self.request.user, *Role.values):
            raise PermissionDenied
        return Station.objects.for_user(self.request.user)


class StationCreateView(LoginRequiredMixin, CreateView):
    """Allow HQ administrators to configure additional stations."""

    model = Station
    fields = ("code", "name", "is_active")
    template_name = "stations/create.html"
    success_url = reverse_lazy("stations:list")

    def dispatch(self, request, *args, **kwargs):
        if not user_has_role(request.user, Role.HQ_ADMIN):
            if not request.user.is_authenticated:
                return self.handle_no_permission()
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
