"""Logistics API views."""

from rest_framework import generics, permissions

from apps.stations.models import _user_station_ids

from .models import CargoManifest, Expedition, ShipmentSchedule, SupplyForecast
from .serializers import (
    CargoManifestSerializer,
    ExpeditionSerializer,
    ShipmentScheduleSerializer,
    SupplyForecastSerializer,
)


class ExpeditionListView(generics.ListCreateAPIView):
    serializer_class = ExpeditionSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Expedition.objects.all()


class ExpeditionDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = ExpeditionSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Expedition.objects.all()


class CargoManifestListView(generics.ListCreateAPIView):
    serializer_class = CargoManifestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = CargoManifest.objects.select_related("expedition")
        exp = self.request.query_params.get("expedition")
        if exp:
            qs = qs.filter(expedition_id=exp)
        return qs


class ShipmentScheduleListView(generics.ListCreateAPIView):
    serializer_class = ShipmentScheduleSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ShipmentSchedule.objects.all()


class SupplyForecastView(generics.ListAPIView):
    serializer_class = SupplyForecastSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = SupplyForecast.objects.select_related("station", "item_category")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs
