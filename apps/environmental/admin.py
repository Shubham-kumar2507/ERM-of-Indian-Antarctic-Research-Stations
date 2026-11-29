"""Environmental admin configuration."""

from django.contrib import admin

from .models import (
    ComplianceReport,
    EnvironmentalImpactLog,
    ProtectedAreaMonitoring,
    WasteRecord,
)


@admin.register(WasteRecord)
class WasteRecordAdmin(admin.ModelAdmin):
    list_display = (
        "station",
        "waste_type",
        "quantity",
        "unit",
        "disposal_method",
        "generated_date",
    )
    list_filter = ("station", "waste_type", "disposal_method")


@admin.register(EnvironmentalImpactLog)
class EnvironmentalImpactLogAdmin(admin.ModelAdmin):
    list_display = ("station", "event_type", "severity", "status", "date_occurred")
    list_filter = ("station", "event_type", "severity", "status")


@admin.register(ComplianceReport)
class ComplianceReportAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "station",
        "report_type",
        "status",
        "period_start",
        "period_end",
    )
    list_filter = ("station", "report_type", "status")


@admin.register(ProtectedAreaMonitoring)
class ProtectedAreaMonitoringAdmin(admin.ModelAdmin):
    list_display = (
        "designation_number",
        "area_name",
        "area_type",
        "station",
        "monitoring_date",
    )
    list_filter = ("station", "area_type")
