"""Environmental compliance serializers."""

from rest_framework import serializers

from .models import (
    ComplianceReport,
    EnvironmentalImpactLog,
    ProtectedAreaMonitoring,
    WasteRecord,
)


class WasteRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = WasteRecord
        fields = "__all__"


class EnvironmentalImpactLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = EnvironmentalImpactLog
        fields = "__all__"


class ComplianceReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplianceReport
        fields = "__all__"


class ProtectedAreaMonitoringSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProtectedAreaMonitoring
        fields = "__all__"
