"""Station configuration views with explicit station scoping."""

from __future__ import annotations

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView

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


class StationDetailView(LoginRequiredMixin, DetailView):
    """Display comprehensive subsystem status for a single station."""

    model = Station
    template_name = "stations/detail.html"
    context_object_name = "station"
    slug_field = "code"
    slug_url_kwarg = "code"

    def get_queryset(self):
        if not user_has_role(self.request.user, *Role.values):
            raise PermissionDenied
        return Station.objects.for_user(self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from apps.core.ai_helpers import get_station_summary

        station = self.object
        ctx["summary"] = get_station_summary(station.pk)
        ctx["buildings"] = station.buildings.all()
        ctx["zones"] = station.zones.all()
        ctx["sensors"] = station.sensors.filter(is_active=True)
        ctx["alerts"] = station.alerts.filter(is_acknowledged=False)[:10]
        return ctx


class StationCreateView(LoginRequiredMixin, CreateView):
    """Allow HQ administrators to configure additional stations."""

    model = Station
    fields = (
        "code",
        "name",
        "station_type",
        "latitude",
        "longitude",
        "elevation",
        "max_capacity",
        "diesel_capacity_liters",
        "has_solar",
        "has_wind",
        "is_active",
    )
    template_name = "stations/create.html"
    success_url = reverse_lazy("stations:list")

    def dispatch(self, request, *args, **kwargs):
        if not user_has_role(request.user, Role.HQ_ADMIN):
            if not request.user.is_authenticated:
                return self.handle_no_permission()
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for optional in (
            "station_type",
            "max_capacity",
            "diesel_capacity_liters",
        ):
            if optional in form.fields:
                form.fields[optional].required = False
        return form

    def form_valid(self, form):
        if not form.instance.station_type:
            form.instance.station_type = Station.StationType.PERMANENT
        if form.instance.max_capacity is None:
            form.instance.max_capacity = 25
        if form.instance.diesel_capacity_liters is None:
            form.instance.diesel_capacity_liters = 0
        return super().form_valid(form)
