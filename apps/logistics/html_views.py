"""Server-rendered HTML views for expedition logistics and supply planning."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import CargoManifest, Expedition, ShipmentSchedule, SupplyForecast


class ExpeditionsDashboardView(LoginRequiredMixin, TemplateView):
    """Expeditions, cargo manifests, ship/flight schedules, and supply forecasts."""

    template_name = "logistics/expeditions.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        ctx.update(
            {
                "expeditions": Expedition.objects.prefetch_related("cargo").all(),
                "shipments": ShipmentSchedule.objects.all(),
                "forecasts": SupplyForecast.objects.filter(
                    station__in=stations
                ).select_related("station", "item_category"),
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        if action == "add_cargo":
            expedition = get_object_or_404(
                Expedition, pk=request.POST.get("expedition_id")
            )
            CargoManifest.objects.create(
                expedition=expedition,
                description=request.POST.get("description", "Cargo Item"),
                quantity=request.POST.get("quantity") or 1,
                weight_kg=request.POST.get("weight_kg") or 0,
                priority=request.POST.get("priority", CargoManifest.Priority.ROUTINE),
                tracking_number=request.POST.get("tracking_number", ""),
            )
            messages.success(
                request, f"Added cargo item to {expedition.expedition_number}."
            )
        return redirect("logistics:expeditions")
