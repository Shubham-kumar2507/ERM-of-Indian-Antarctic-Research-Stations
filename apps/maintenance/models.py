"""Equipment asset registry, work orders, schedules, and predictive maintenance."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.stations.models import StationScopedQuerySet


class AssetCategory(models.Model):
    """Grouping for station equipment (generators, snow vehicles, scientific gear)."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        verbose_name_plural = "asset categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Asset(models.Model):
    """Physical equipment tracked at an Antarctic station."""

    class Status(models.TextChoices):
        OPERATIONAL = "operational", "Operational"
        DEGRADED = "degraded", "Degraded"
        UNDER_MAINTENANCE = "under_maintenance", "Under Maintenance"
        OUT_OF_SERVICE = "out_of_service", "Out of Service"
        DECOMMISSIONED = "decommissioned", "Decommissioned"

    class Criticality(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="assets"
    )
    category = models.ForeignKey(
        AssetCategory, on_delete=models.PROTECT, related_name="assets"
    )
    name = models.CharField(max_length=200)
    asset_tag = models.CharField(max_length=64, unique=True)
    serial_number = models.CharField(max_length=128, blank=True, default="")
    manufacturer = models.CharField(max_length=128, blank=True, default="")
    model_number = models.CharField(max_length=128, blank=True, default="")
    purchase_date = models.DateField(null=True, blank=True)
    warranty_expiry = models.DateField(null=True, blank=True)
    location_description = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.OPERATIONAL
    )
    criticality = models.CharField(
        max_length=16, choices=Criticality.choices, default=Criticality.MEDIUM
    )
    specifications = models.JSONField(default=dict, blank=True)
    photo = models.ImageField(upload_to="maintenance/assets/", null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["station", "criticality", "name"]

    def __str__(self) -> str:
        return f"{self.asset_tag} — {self.name}"


class WorkOrder(models.Model):
    """Maintenance task assigned against an equipment asset."""

    class WorkType(models.TextChoices):
        PREVENTIVE = "preventive", "Preventive"
        CORRECTIVE = "corrective", "Corrective"
        EMERGENCY = "emergency", "Emergency"
        INSPECTION = "inspection", "Inspection"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        ASSIGNED = "assigned", "Assigned"
        IN_PROGRESS = "in_progress", "In Progress"
        ON_HOLD = "on_hold", "On Hold"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="work_orders"
    )
    asset = models.ForeignKey(
        Asset, on_delete=models.CASCADE, related_name="work_orders"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    work_type = models.CharField(max_length=16, choices=WorkType.choices)
    priority = models.CharField(
        max_length=12, choices=Priority.choices, default=Priority.MEDIUM
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_work_orders",
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="requested_work_orders",
    )
    scheduled_date = models.DateTimeField()
    completed_date = models.DateTimeField(null=True, blank=True)
    estimated_hours = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True
    )
    actual_hours = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True
    )
    parts_used = models.JSONField(default=list, blank=True)
    findings = models.TextField(blank=True, default="")
    actions_taken = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"WO#{self.pk}: {self.title} ({self.status})"


class MaintenanceSchedule(models.Model):
    """Recurring preventive maintenance cadence for an asset."""

    class Frequency(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"
        QUARTERLY = "quarterly", "Quarterly"
        ANNUALLY = "annually", "Annually"

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="schedules")
    task_description = models.CharField(max_length=300)
    frequency = models.CharField(max_length=16, choices=Frequency.choices)
    last_performed = models.DateTimeField(null=True, blank=True)
    next_due = models.DateTimeField()
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["next_due"]

    def __str__(self) -> str:
        return f"{self.asset.asset_tag} — {self.frequency}: {self.task_description}"


class PredictiveMaintenanceFlag(models.Model):
    """AI/telemetry-driven warning predicting impending equipment failure."""

    class FlagType(models.TextChoices):
        VIBRATION = "vibration_anomaly", "Vibration Anomaly"
        TEMP_RISE = "temperature_rise", "Temperature Rise"
        PERF_DROP = "performance_drop", "Performance Drop"
        NOISE = "noise", "Abnormal Noise"
        WEAR = "wear_indicator", "Wear Indicator"

    asset = models.ForeignKey(
        Asset, on_delete=models.CASCADE, related_name="predictive_flags"
    )
    sensor = models.ForeignKey(
        "telemetry.Sensor",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="predictive_flags",
    )
    flag_type = models.CharField(max_length=24, choices=FlagType.choices)
    confidence = models.FloatField(help_text="Confidence score between 0.0 and 1.0")
    details = models.TextField()
    recommended_action = models.TextField()
    is_addressed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.asset.asset_tag}: {self.get_flag_type_display()} ({self.confidence:.0%})"
