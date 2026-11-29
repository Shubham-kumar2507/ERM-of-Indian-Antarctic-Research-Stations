"""Safety API views with station scoping."""

from rest_framework import generics, permissions

from apps.stations.models import _user_station_ids

from .models import EmergencyDrill, FieldParty, SOSAlert, WeatherAlert
from .serializers import (
    EmergencyDrillSerializer,
    FieldCheckInSerializer,
    FieldPartySerializer,
    SOSAlertSerializer,
    WeatherAlertSerializer,
)


class SOSCreateView(generics.CreateAPIView):
    serializer_class = SOSAlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(triggered_by=self.request.user)


class SOSListView(generics.ListAPIView):
    serializer_class = SOSAlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = SOSAlert.objects.select_related("station", "triggered_by")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class FieldPartyListView(generics.ListCreateAPIView):
    serializer_class = FieldPartySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = FieldParty.objects.select_related("station", "leader")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class FieldCheckInCreateView(generics.CreateAPIView):
    serializer_class = FieldCheckInSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(checked_in_by=self.request.user)


class WeatherAlertListView(generics.ListCreateAPIView):
    serializer_class = WeatherAlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = WeatherAlert.objects.filter(is_active=True).select_related("station")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        return qs


class DrillScheduleView(generics.ListCreateAPIView):
    serializer_class = EmergencyDrillSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = EmergencyDrill.objects.all()
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        return qs
