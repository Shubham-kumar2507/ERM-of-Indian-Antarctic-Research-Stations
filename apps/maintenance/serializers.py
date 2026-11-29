"""Maintenance serializers."""

from rest_framework import serializers

from .models import (
    Asset,
    AssetCategory,
    MaintenanceSchedule,
    PredictiveMaintenanceFlag,
    WorkOrder,
)


class AssetCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AssetCategory
        fields = "__all__"


class AssetSerializer(serializers.ModelSerializer):
    station_code = serializers.CharField(source="station.code", read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Asset
        fields = "__all__"


class WorkOrderSerializer(serializers.ModelSerializer):
    asset_name = serializers.CharField(source="asset.name", read_only=True)

    class Meta:
        model = WorkOrder
        fields = "__all__"


class MaintenanceScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceSchedule
        fields = "__all__"


class PredictiveMaintenanceFlagSerializer(serializers.ModelSerializer):
    asset_name = serializers.CharField(source="asset.name", read_only=True)

    class Meta:
        model = PredictiveMaintenanceFlag
        fields = "__all__"
