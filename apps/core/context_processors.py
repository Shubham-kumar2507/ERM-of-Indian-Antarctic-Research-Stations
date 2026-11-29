"""Context processors for the core app."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.db import OperationalError, ProgrammingError
from django.http import HttpRequest


def station_mode(request: HttpRequest) -> dict[str, Any]:
    """Add STATION_MODE, alert counts, and accessible stations to template context."""
    ctx: dict[str, Any] = {
        "STATION_MODE": getattr(settings, "STATION_MODE", "station"),
        "ACTIVE_ALERTS_COUNT": 0,
        "ACTIVE_SOS_COUNT": 0,
        "ACCESSIBLE_STATIONS": [],
        "SELECTED_STATION": None,
    }
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return ctx

    try:
        from apps.safety.models import SOSAlert
        from apps.stations.models import Station
        from apps.telemetry.models import Alert

        stations = list(Station.objects.for_user(user).filter(is_active=True))
        ctx["ACCESSIBLE_STATIONS"] = stations
        station_code = request.GET.get("station") or request.session.get(
            "selected_station"
        )
        selected = next((s for s in stations if s.code == station_code), None)
        if selected is None and stations:
            selected = stations[0]
        ctx["SELECTED_STATION"] = selected

        station_ids = [s.pk for s in stations]
        if station_ids:
            ctx["ACTIVE_ALERTS_COUNT"] = Alert.objects.filter(
                station_id__in=station_ids, is_acknowledged=False
            ).count()
            ctx["ACTIVE_SOS_COUNT"] = SOSAlert.objects.filter(
                station_id__in=station_ids, status="active"
            ).count()
    except (OperationalError, ProgrammingError, Exception):
        pass

    return ctx
