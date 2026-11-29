"""Server-rendered HTML views for IoT telemetry and alert management."""

from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import Alert, Sensor, SensorReading


class SensorDashboardView(LoginRequiredMixin, TemplateView):
    """Display active sensors, latest telemetry readings, and time-series charts."""

    template_name = "telemetry/sensor_dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        station_code = self.request.GET.get("station")
        sensors = Sensor.objects.filter(
            station__in=stations, is_active=True
        ).select_related("station")
        if station_code:
            sensors = sensors.filter(station__code=station_code)

        sensor_cards = []
        chart_series = {}
        for sensor in sensors:
            latest = sensor.readings.order_by("-timestamp").first()
            recent = list(sensor.readings.order_by("-timestamp")[:24])[::-1]
            status_state = "nominal"
            if latest:
                if (
                    sensor.critical_min is not None
                    and latest.value < sensor.critical_min
                ) or (
                    sensor.critical_max is not None
                    and latest.value > sensor.critical_max
                ):
                    status_state = "critical"
                elif (
                    sensor.min_threshold is not None
                    and latest.value < sensor.min_threshold
                ) or (
                    sensor.max_threshold is not None
                    and latest.value > sensor.max_threshold
                ):
                    status_state = "warning"

            sensor_cards.append(
                {
                    "sensor": sensor,
                    "latest": latest,
                    "status_state": status_state,
                }
            )
            if sensor.sensor_type in (
                "temperature",
                "power_load",
                "fuel_level",
                "wind_speed",
            ):
                chart_series[sensor.code] = {
                    "name": f"{sensor.station.code.upper()} · {sensor.name}",
                    "unit": sensor.unit,
                    "points": [
                        {
                            "t": r.timestamp.strftime("%m-%d %H:%M"),
                            "v": round(r.value, 2),
                        }
                        for r in recent
                    ],
                }

        ctx.update(
            {
                "stations": stations,
                "selected_station": station_code or "",
                "sensor_cards": sensor_cards,
                "chart_series_json": json.dumps(chart_series),
            }
        )
        return ctx

    def post(self, request):
        """Allow manual/test telemetry packet submission from the HUD console."""
        sensor_code = request.POST.get("sensor_code")
        raw_val = request.POST.get("value")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        sensor = get_object_or_404(
            Sensor, code=sensor_code, station_id__in=station_ids, is_active=True
        )
        try:
            value = float(raw_val)
        except (TypeError, ValueError):
            messages.error(request, "Invalid numeric reading value.")
            return redirect("telemetry:dashboard")

        SensorReading.objects.create(
            sensor=sensor,
            value=value,
            timestamp=timezone.now(),
            quality=SensorReading.Quality.GOOD,
            raw_payload={"source": "hud_manual", "user": request.user.username},
        )
        messages.success(request, f"Ingested {sensor.code}: {value} {sensor.unit}")
        return redirect("telemetry:dashboard")


class AlertCenterView(LoginRequiredMixin, TemplateView):
    """Alert center displaying info, warning, and critical alerts."""

    template_name = "telemetry/alerts.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        alerts = Alert.objects.filter(station__in=stations).select_related(
            "station", "sensor", "acknowledged_by"
        )
        severity = self.request.GET.get("severity")
        if severity:
            alerts = alerts.filter(severity=severity)
        show = self.request.GET.get("show", "active")
        if show == "active":
            alerts = alerts.filter(is_acknowledged=False)

        ctx.update(
            {
                "alerts": alerts[:100],
                "severity_filter": severity or "",
                "show_filter": show,
            }
        )
        return ctx


class AcknowledgeAlertView(LoginRequiredMixin, View):
    """POST handler to acknowledge an alert from the UI."""

    def post(self, request, pk: int):
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        alert = get_object_or_404(Alert, pk=pk, station_id__in=station_ids)
        alert.is_acknowledged = True
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save(
            update_fields=["is_acknowledged", "acknowledged_by", "acknowledged_at"]
        )
        messages.success(request, f"Acknowledged alert: {alert.title}")
        return redirect(request.POST.get("next") or "telemetry:alerts")
