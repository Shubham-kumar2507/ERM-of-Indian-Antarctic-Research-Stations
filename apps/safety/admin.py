"""Safety admin."""

from django.contrib import admin

from .models import (
    EmergencyDrill,
    EscalationStep,
    EvacuationChecklist,
    FieldCheckIn,
    FieldParty,
    GeoFence,
    SOSAlert,
    WeatherAlert,
)


@admin.register(SOSAlert)
class SOSAlertAdmin(admin.ModelAdmin):
    list_display = ("station", "alert_type", "status", "triggered_by", "created_at")
    list_filter = ("status", "alert_type", "station")


@admin.register(EscalationStep)
class EscalationStepAdmin(admin.ModelAdmin):
    list_display = ("sos_alert", "step_number", "contact_role", "response_received")


@admin.register(FieldParty)
class FieldPartyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "station",
        "leader",
        "status",
        "departure_date",
        "expected_return",
    )
    list_filter = ("status", "station")


@admin.register(FieldCheckIn)
class FieldCheckInAdmin(admin.ModelAdmin):
    list_display = ("party", "checked_in_by", "all_members_ok", "timestamp")


@admin.register(GeoFence)
class GeoFenceAdmin(admin.ModelAdmin):
    list_display = ("name", "station", "is_active")


@admin.register(WeatherAlert)
class WeatherAlertAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "station",
        "alert_type",
        "severity",
        "is_active",
        "issued_at",
    )
    list_filter = ("station", "severity", "is_active")


@admin.register(EmergencyDrill)
class EmergencyDrillAdmin(admin.ModelAdmin):
    list_display = ("station", "drill_type", "status", "scheduled_date")
    list_filter = ("station", "drill_type", "status")


@admin.register(EvacuationChecklist)
class EvacuationChecklistAdmin(admin.ModelAdmin):
    list_display = ("name", "station", "version", "is_active")
