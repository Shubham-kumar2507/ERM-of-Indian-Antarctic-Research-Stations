"""Logistics serializers."""

from rest_framework import serializers

from .models import CargoManifest, Expedition, ShipmentSchedule, SupplyForecast


class ExpeditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expedition
        fields = "__all__"


class CargoManifestSerializer(serializers.ModelSerializer):
    class Meta:
        model = CargoManifest
        fields = "__all__"


class ShipmentScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShipmentSchedule
        fields = "__all__"


class SupplyForecastSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplyForecast
        fields = "__all__"
