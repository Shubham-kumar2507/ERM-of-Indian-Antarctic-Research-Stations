"""Mission Control, Energy & Utilities, and Digital Twin server-rendered views."""

from __future__ import annotations

import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.views.generic import TemplateView

from apps.accounts.models import Role
from apps.accounts.permissions import user_has_role
from apps.core.ai_helpers import (
    get_digital_twin_data,
    get_fuel_forecast,
    get_power_summary,
    get_predictive_alerts,
    get_station_summary,
)
from apps.logistics.models import Expedition
from apps.personnel.models import ExpeditionMember
from apps.research.models import ResearchProject
from apps.safety.models import FieldParty, SOSAlert, WeatherAlert
from apps.stations.models import Station
from apps.telemetry.models import Alert


class MissionControlView(LoginRequiredMixin, TemplateView):
    """Primary Antarctic Mission Control HUD."""

    template_name = "dashboard/mission_control.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not user_has_role(
            request.user, *Role.values
        ):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        summaries = [get_station_summary(s.pk) for s in stations]

        selected_code = self.request.GET.get("station")
        if selected_code:
            self.request.session["selected_station"] = selected_code
        active_summary = next(
            (item for item in summaries if item["station"]["code"] == selected_code),
            summaries[0] if summaries else None,
        )

        station_ids = [s.pk for s in stations]
        alerts = Alert.objects.filter(
            station_id__in=station_ids, is_acknowledged=False
        ).select_related("station", "sensor")[:12]
        sos_alerts = SOSAlert.objects.filter(
            station_id__in=station_ids, status="active"
        ).select_related("station", "triggered_by")[:5]
        weather_alerts = WeatherAlert.objects.filter(
            station_id__in=station_ids, is_active=True
        ).select_related("station")[:5]
        field_parties = FieldParty.objects.filter(
            station_id__in=station_ids,
            status__in=["deployed", "returning", "overdue"],
        ).select_related("station", "leader")

        globe_markers = []
        for s_sum in summaries:
            st = s_sum["station"]
            if st["latitude"] is not None and st["longitude"] is not None:
                globe_markers.append(
                    {
                        "name": st["name"],
                        "code": st["code"],
                        "lat": st["latitude"],
                        "lon": st["longitude"],
                        "type": "station",
                        "temp": s_sum["telemetry"]
                        .get("temperature", {})
                        .get("value", -18),
                        "power": s_sum["telemetry"]
                        .get("power_load", {})
                        .get("value", 120),
                        "alerts": s_sum["health"]["critical_alerts"],
                    }
                )
        for party in field_parties:
            checkin = party.check_ins.order_by("-timestamp").first()
            if checkin:
                globe_markers.append(
                    {
                        "name": party.name,
                        "code": party.station.code,
                        "lat": checkin.latitude,
                        "lon": checkin.longitude,
                        "type": "field_party",
                        "status": party.status,
                    }
                )

        power_chart = (
            get_power_summary(active_summary["station"]["id"], days=7)
            if active_summary
            else {"metrics": {}, "series": [], "renewable_share_pct": 0}
        )

        next_exp = (
            Expedition.objects.filter(status__in=["planning", "loading", "in_transit"])
            .order_by("departure_date")
            .first()
        )
        predictive = get_predictive_alerts(user=self.request.user)[:6]

        ctx.update(
            {
                "station_summaries": summaries,
                "active_summary": active_summary,
                "alerts": alerts,
                "sos_alerts": sos_alerts,
                "weather_alerts": weather_alerts,
                "field_parties": field_parties,
                "predictive_alerts": predictive,
                "total_personnel": ExpeditionMember.objects.filter(
                    station_id__in=station_ids, is_currently_present=True
                ).count(),
                "active_projects": ResearchProject.objects.filter(
                    station_id__in=station_ids, status="active"
                ).count(),
                "next_expedition": next_exp,
                "globe_markers_json": json.dumps(globe_markers),
                "power_chart_json": json.dumps(power_chart),
            }
        )
        return ctx


class EnergyDashboardView(LoginRequiredMixin, TemplateView):
    """Energy mix, fuel burn-rate forecasting, water, and waste-heat view."""

    template_name = "dashboard/energy.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        selected_code = self.request.GET.get("station")
        station = next((s for s in stations if s.code == selected_code), None)
        if station is None and stations:
            station = stations[0]

        if station:
            power = get_power_summary(station.pk, days=7)
            fuel = get_fuel_forecast(station.pk)
            summary = get_station_summary(station.pk)
        else:
            power = {
                "metrics": {},
                "series": [],
                "renewable_share_pct": 0,
                "waste_heat_recovery_kw": 0,
            }
            fuel = {"projection": [], "current_pct": 0, "days_remaining": 0}
            summary = {"telemetry": {}}

        ctx.update(
            {
                "stations": stations,
                "station": station,
                "power": power,
                "fuel": fuel,
                "summary": summary,
                "power_json": json.dumps(power),
                "fuel_json": json.dumps(fuel),
            }
        )
        return ctx


class DigitalTwinView(LoginRequiredMixin, TemplateView):
    """Interactive station digital twin schematic view."""

    template_name = "dashboard/digital_twin.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        selected_code = self.request.GET.get("station")
        station = next((s for s in stations if s.code == selected_code), None)
        if station is None and stations:
            station = stations[0]

        twin = get_digital_twin_data(station.pk) if station else {}
        ctx.update(
            {
                "stations": stations,
                "station": station,
                "twin": twin,
                "twin_json": json.dumps(twin, default=str),
            }
        )
        return ctx


class TickerPartialView(LoginRequiredMixin, TemplateView):
    """HTMX partial returning latest live scrolling ticker events."""

    template_name = "dashboard/_ticker_partial.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        station_ids = list(
            Station.objects.for_user(self.request.user).values_list("pk", flat=True)
        )
        alerts = Alert.objects.filter(station_id__in=station_ids).select_related(
            "station"
        )[:6]
        sos = SOSAlert.objects.filter(
            station_id__in=station_ids, status="active"
        ).select_related("station")[:3]
        events = []
        for s in sos:
            events.append(
                f"🆘 SOS [{s.station.code.upper()}] {s.get_alert_type_display()}: {s.message[:60]}"
            )
        for a in alerts:
            icon = (
                "🔴"
                if a.severity == "critical"
                else ("🟡" if a.severity == "warning" else "🔵")
            )
            events.append(f"{icon} [{a.station.code.upper()}] {a.title}")
        if not events:
            events = [
                f"✅ ALL STATIONS NOMINAL — SYNC LINK ACTIVE ({timezone.now():%H:%M UTC})"
            ]
        ctx["ticker_events"] = events
        return ctx
