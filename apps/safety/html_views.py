"""Server-rendered HTML views for SOS emergency response and field-party tracking."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import (
    EmergencyDrill,
    EscalationStep,
    EvacuationChecklist,
    FieldCheckIn,
    FieldParty,
    GeoFence,
    SOSAlert,
    WeatherAlert,
)


class SOSCommandView(LoginRequiredMixin, TemplateView):
    """SOS emergency trigger, escalation chain, weather alerts, drills, and checklists."""

    template_name = "safety/sos.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        ctx.update(
            {
                "stations": stations,
                "sos_alerts": SOSAlert.objects.filter(station__in=stations)
                .select_related("station", "triggered_by")
                .prefetch_related("escalation_steps")[:20],
                "weather_alerts": WeatherAlert.objects.filter(
                    station__in=stations, is_active=True
                ).select_related("station"),
                "drills": EmergencyDrill.objects.filter(
                    station__in=stations
                ).select_related("station")[:10],
                "checklists": EvacuationChecklist.objects.filter(
                    station__in=stations, is_active=True
                ).select_related("station"),
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "trigger_sos":
            station = get_object_or_404(
                Station, pk=request.POST.get("station_id"), pk__in=station_ids
            )
            sos = SOSAlert.objects.create(
                station=station,
                triggered_by=request.user,
                alert_type=request.POST.get("alert_type", SOSAlert.AlertType.OTHER),
                location_description=request.POST.get(
                    "location_description", "Station Sector"
                ),
                message=request.POST.get(
                    "message", "Emergency SOS activated via Mission Control"
                ),
            )
            for idx, (role, method) in enumerate(
                [
                    ("Station Leader", EscalationStep.ContactMethod.RADIO),
                    ("Station Medical Officer", EscalationStep.ContactMethod.RADIO),
                    (
                        "NCPOR HQ Duty Officer (Goa)",
                        EscalationStep.ContactMethod.SAT_PHONE,
                    ),
                ],
                start=1,
            ):
                EscalationStep.objects.create(
                    sos_alert=sos,
                    step_number=idx,
                    contact_role=role,
                    contact_method=method,
                    contacted_at=timezone.now() if idx == 1 else None,
                )
            messages.error(
                request,
                f"SOS ACTIVATED for {station.name}! Escalation chain triggered.",
            )
        elif action == "resolve_sos":
            sos = get_object_or_404(
                SOSAlert, pk=request.POST.get("sos_id"), station_id__in=station_ids
            )
            sos.status = SOSAlert.Status.RESOLVED
            sos.resolved_by = request.user
            sos.resolved_at = timezone.now()
            sos.resolution_notes = request.POST.get(
                "resolution_notes", "Resolved by command."
            )
            sos.save()
            messages.success(request, f"SOS #{sos.pk} marked resolved.")
        return redirect("safety:sos")


class FieldPartiesView(LoginRequiredMixin, TemplateView):
    """Field-party positions, check-in log, and geofence status."""

    template_name = "safety/field_parties.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        parties = (
            FieldParty.objects.filter(station__in=stations)
            .select_related("station", "leader")
            .prefetch_related("check_ins")
        )
        ctx.update(
            {
                "parties": parties,
                "geofences": GeoFence.objects.filter(
                    station__in=stations, is_active=True
                ),
            }
        )
        return ctx

    def post(self, request):
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        party = get_object_or_404(
            FieldParty, pk=request.POST.get("party_id"), station_id__in=station_ids
        )
        FieldCheckIn.objects.create(
            party=party,
            checked_in_by=request.user,
            latitude=float(
                request.POST.get("latitude", party.station.latitude or -70.0)
            ),
            longitude=float(
                request.POST.get("longitude", party.station.longitude or 11.7)
            ),
            conditions=request.POST.get("conditions", "Clear visibility"),
            all_members_ok=request.POST.get("all_members_ok", "on") == "on",
            issues_reported=request.POST.get("issues_reported", ""),
        )
        messages.success(request, f"Logged field check-in for {party.name}.")
        return redirect("safety:field_parties")
