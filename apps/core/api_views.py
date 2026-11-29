"""Core AI assistant, station summary, fuel forecast, and digital twin API views."""

from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stations.models import Station

from .ai_helpers import (
    get_digital_twin_data,
    get_fuel_forecast,
    get_power_summary,
    get_predictive_alerts,
    get_station_summary,
    parse_nl_query,
)


def _resolve_station(request, station_code: str | None) -> Station:
    qs = Station.objects.for_user(request.user).filter(is_active=True)
    if station_code:
        return get_object_or_404(qs, code=station_code)
    station = qs.first()
    if station is None:
        return get_object_or_404(Station, pk=-1)
    return station


class NLQueryView(APIView):
    """Natural-language assistant endpoint."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request) -> Response:
        query = request.data.get("query", "")
        if not query or not str(query).strip():
            return Response(
                {"detail": "Provide a 'query' string."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = parse_nl_query(str(query), user=request.user)
        return Response(result)


class StationSummaryView(APIView):
    """Comprehensive live operational summary for a station."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, code: str | None = None) -> Response:
        station = _resolve_station(request, code or request.query_params.get("station"))
        return Response(get_station_summary(station.pk))


class FuelForecastView(APIView):
    """Fuel stock burn-rate forecast endpoint."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, code: str | None = None) -> Response:
        station = _resolve_station(request, code or request.query_params.get("station"))
        return Response(get_fuel_forecast(station.pk))


class PowerSummaryView(APIView):
    """Power generation mix and load curve endpoint."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, code: str | None = None) -> Response:
        station = _resolve_station(request, code or request.query_params.get("station"))
        days = int(request.query_params.get("days", 7))
        return Response(get_power_summary(station.pk, days=days))


class PredictiveAlertsView(APIView):
    """AI predictive advisories across fuel, equipment, supply, and safety."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request) -> Response:
        station_code = request.query_params.get("station")
        station_id = None
        if station_code:
            station_id = _resolve_station(request, station_code).pk
        return Response(
            {
                "advisories": get_predictive_alerts(
                    station_id=station_id, user=request.user
                )
            }
        )


class DigitalTwinView(APIView):
    """Digital twin live subsystem telemetry payload."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, code: str | None = None) -> Response:
        station = _resolve_station(request, code or request.query_params.get("station"))
        return Response(get_digital_twin_data(station.pk))
