"""Admin views for telemetry models."""

from django.contrib import admin

from .models import Alert, AlertRule, AnomalyDetection, Sensor, SensorReading


@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "station", "sensor_type", "is_active")
    list_filter = ("station", "sensor_type", "is_active")
    search_fields = ("code", "name")


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display = ("sensor", "value", "timestamp", "quality")
    list_filter = ("sensor__station", "quality")
    date_hierarchy = "timestamp"
    raw_id_fields = ("sensor",)


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("title", "station", "severity", "is_acknowledged", "created_at")
    list_filter = ("station", "severity", "is_acknowledged")
    search_fields = ("title",)


@admin.register(AlertRule)
class AlertRuleAdmin(admin.ModelAdmin):
    list_display = (
        "station",
        "sensor_type",
        "condition",
        "threshold_value",
        "severity",
        "is_active",
    )
    list_filter = ("station", "sensor_type", "severity", "is_active")


@admin.register(AnomalyDetection)
class AnomalyDetectionAdmin(admin.ModelAdmin):
    list_display = ("sensor", "algorithm", "is_active", "last_run")
    list_filter = ("algorithm", "is_active")
