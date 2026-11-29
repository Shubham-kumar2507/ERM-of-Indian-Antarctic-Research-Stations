"""Environmental compliance models aligned with the Antarctic Treaty Environmental Protocol."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.stations.models import StationScopedQuerySet


class WasteRecord(models.Model):
    """Waste generation and disposal tracking per Madrid Protocol Annex III."""

    class WasteType(models.TextChoices):
        GENERAL = "general", "General Non-Hazardous"
        RECYCLABLE = "recyclable", "Recyclable (Metal/Glass/Plastic)"
        HAZARDOUS = "hazardous", "Hazardous Waste"
        MEDICAL = "medical", "Bio-Medical Waste"
        ELECTRONIC = "electronic", "E-Waste"
        FOOD = "food", "Food / Kitchen Waste"
        SEWAGE = "sewage", "Sewage / Greywater"
        CHEMICAL = "chemical", "Laboratory Chemical"

    class Unit(models.TextChoices):
        KG = "kg", "kg"
        L = "L", "L"
        UNITS = "units", "units"
        BAGS = "bags", "bags"

    class DisposalMethod(models.TextChoices):
        INCINERATION = "incineration", "Incineration"
        COMPACTION = "compaction", "Compaction"
        STORAGE = "storage_for_removal", "Stored for Ship Removal"
        TREATMENT = "treatment", "Biological / Chemical Treatment"
        RECYCLING = "recycling", "Recycling / Reuse"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="waste_records"
    )
    waste_type = models.CharField(max_length=16, choices=WasteType.choices)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=8, choices=Unit.choices, default=Unit.KG)
    disposal_method = models.CharField(max_length=24, choices=DisposalMethod.choices)
    generated_date = models.DateTimeField()
    disposed_date = models.DateTimeField(null=True, blank=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    storage_location = models.CharField(max_length=200, blank=True, default="")
    removal_expedition = models.ForeignKey(
        "logistics.Expedition",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="retrograde_waste",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-generated_date"]

    def __str__(self) -> str:
        return f"{self.station.code} {self.get_waste_type_display()}: {self.quantity} {self.unit}"


class EnvironmentalImpactLog(models.Model):
    """Environmental incidents and operational impact audit log."""

    class EventType(models.TextChoices):
        FUEL_SPILL = "fuel_spill", "Fuel / Oil Spill"
        WASTE_INCIDENT = "waste_incident", "Waste Containment Incident"
        WILDLIFE = "wildlife_disturbance", "Wildlife Disturbance"
        NOISE = "noise_impact", "Noise Impact"
        CONSTRUCTION = "construction", "Construction / Modification"
        VEHICLE = "vehicle_activity", "Field Vehicle Impact"
        OTHER = "other", "Other"

    class Severity(models.TextChoices):
        NEGLIGIBLE = "negligible", "Negligible"
        MINOR = "minor", "Minor"
        MODERATE = "moderate", "Moderate"
        SIGNIFICANT = "significant", "Significant"
        MAJOR = "major", "Major"

    class Status(models.TextChoices):
        REPORTED = "reported", "Reported"
        INVESTIGATING = "under_investigation", "Under Investigation"
        RESOLVED = "resolved", "Resolved"
        ESCALATED = "escalated", "Escalated to HQ"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="impact_logs"
    )
    event_type = models.CharField(max_length=24, choices=EventType.choices)
    severity = models.CharField(max_length=16, choices=Severity.choices)
    date_occurred = models.DateTimeField()
    location_description = models.CharField(max_length=200)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    description = models.TextField()
    immediate_action = models.TextField(blank=True, default="")
    corrective_measures = models.TextField(blank=True, default="")
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="reported_impacts",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_impacts",
    )
    protocol_reference = models.CharField(
        max_length=120,
        blank=True,
        default="Madrid Protocol Annex III/IV",
    )
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.REPORTED
    )
    attachments = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-date_occurred"]

    def __str__(self) -> str:
        return (
            f"[{self.severity}] {self.get_event_type_display()} @ {self.station.code}"
        )


class ComplianceReport(models.Model):
    """Auto-generated or manual Antarctic Treaty compliance report."""

    class ReportType(models.TextChoices):
        ANNUAL = "annual", "Annual Treaty Report"
        QUARTERLY = "quarterly", "Quarterly Audit"
        INCIDENT = "incident", "Incident Report"
        AUDIT = "audit", "Internal Audit"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        REVIEW = "review", "Under Review"
        APPROVED = "approved", "Approved"
        SUBMITTED = "submitted", "Submitted to MoES/CEP"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="compliance_reports"
    )
    report_type = models.CharField(max_length=16, choices=ReportType.choices)
    title = models.CharField(max_length=250)
    period_start = models.DateField()
    period_end = models.DateField()
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    content = models.JSONField(default=dict, blank=True)
    file = models.FileField(upload_to="compliance_reports/", null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    submitted_to = models.CharField(max_length=200, blank=True, default="")
    submitted_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-generated_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_status_display()})"


class ProtectedAreaMonitoring(models.Model):
    """Monitoring logs for ASPA, ASMA, and Historic Sites (Antarctic Treaty Annex V)."""

    class AreaType(models.TextChoices):
        ASPA = "aspa", "ASPA (Antarctic Specially Protected Area)"
        ASMA = "asma", "ASMA (Antarctic Specially Managed Area)"
        HISTORIC = "historic_site", "Historic Site / Monument"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="protected_areas"
    )
    area_name = models.CharField(max_length=200)
    area_type = models.CharField(max_length=16, choices=AreaType.choices)
    designation_number = models.CharField(max_length=32)
    monitoring_date = models.DateField()
    observer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    observations = models.TextField()
    human_impact_assessment = models.TextField(blank=True, default="")
    wildlife_observations = models.JSONField(default=list, blank=True)
    photos = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-monitoring_date"]

    def __str__(self) -> str:
        return f"{self.designation_number}: {self.area_name}"
