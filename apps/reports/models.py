"""Reporting, scheduled exports, and personal dashboard widget models."""

from __future__ import annotations

from django.conf import settings
from django.db import models


class ReportType(models.TextChoices):
    STATION_STATUS = "station_status", "Station Status Overview"
    TELEMETRY_SUMMARY = "telemetry_summary", "Telemetry Summary"
    INVENTORY_STATUS = "inventory_status", "Inventory & Stock Status"
    PERSONNEL_ROSTER = "personnel_roster", "Personnel Roster"
    MAINTENANCE_SUMMARY = "maintenance_summary", "Equipment & Maintenance"
    ENVIRONMENTAL_COMPLIANCE = "environmental_compliance", "Environmental Compliance"
    EXPEDITION_LOG = "expedition_log", "Expedition & Cargo Log"
    RESEARCH_SUMMARY = "research_summary", "Research Projects Summary"
    FUEL_FORECAST = "fuel_forecast", "Fuel & Energy Forecast"
    SAFETY_INCIDENTS = "safety_incidents", "Safety & Emergency Log"
    CUSTOM = "custom", "Custom Report"


class ReportTemplate(models.Model):
    """Reusable report blueprint."""

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    report_type = models.CharField(max_length=32, choices=ReportType.choices)
    template_config = models.JSONField(default=dict, blank=True)
    is_system = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_report_type_display()})"


class GeneratedReport(models.Model):
    """Archive of exported PDF, Excel, CSV, or JSON reports."""

    class Format(models.TextChoices):
        PDF = "pdf", "PDF"
        EXCEL = "excel", "Excel (.xlsx)"
        CSV = "csv", "CSV"
        JSON = "json", "JSON"

    template = models.ForeignKey(
        ReportTemplate, on_delete=models.SET_NULL, null=True, blank=True
    )
    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_reports",
    )
    title = models.CharField(max_length=250)
    report_type = models.CharField(max_length=32, choices=ReportType.choices)
    format = models.CharField(max_length=10, choices=Format.choices)
    parameters = models.JSONField(default=dict, blank=True)
    file = models.FileField(upload_to="reports/", null=True, blank=True)
    file_size = models.IntegerField(default=0)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    generated_at = models.DateTimeField(auto_now_add=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-generated_at"]

    def __str__(self) -> str:
        return f"{self.title} [{self.format.upper()}]"


class ScheduledReport(models.Model):
    """Recurring automated report delivery."""

    class Frequency(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"
        QUARTERLY = "quarterly", "Quarterly"

    template = models.ForeignKey(ReportTemplate, on_delete=models.CASCADE)
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, null=True, blank=True
    )
    frequency = models.CharField(max_length=16, choices=Frequency.choices)
    recipients = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    last_generated = models.DateTimeField(null=True, blank=True)
    next_generation = models.DateTimeField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["next_generation"]

    def __str__(self) -> str:
        return f"{self.template.name} ({self.frequency})"


class DashboardWidget(models.Model):
    """User-customizable mission control widget configuration."""

    class WidgetType(models.TextChoices):
        GAUGE = "gauge", "Gauge"
        CHART = "chart", "Chart"
        COUNTER = "counter", "Counter"
        TABLE = "table", "Table"
        MAP = "map", "Map"
        TIMELINE = "timeline", "Timeline"
        STATUS = "status", "Status"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, null=True, blank=True
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="dashboard_widgets",
    )
    widget_type = models.CharField(max_length=16, choices=WidgetType.choices)
    title = models.CharField(max_length=150)
    data_source = models.CharField(max_length=120)
    config = models.JSONField(default=dict, blank=True)
    position_x = models.IntegerField(default=0)
    position_y = models.IntegerField(default=0)
    width = models.IntegerField(default=1)
    height = models.IntegerField(default=1)
    is_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position_y", "position_x"]

    def __str__(self) -> str:
        return f"{self.title} ({self.widget_type})"
