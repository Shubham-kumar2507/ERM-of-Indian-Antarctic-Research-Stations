"""Safety models — SOS, field parties, weather alerts, drills."""

from __future__ import annotations

from django.conf import settings
from django.db import models


class SOSAlert(models.Model):
    class AlertType(models.TextChoices):
        MEDICAL = "medical", "Medical"
        FIRE = "fire", "Fire"
        STRUCTURAL = "structural", "Structural"
        WEATHER = "weather", "Weather"
        MISSING = "personnel_missing", "Personnel Missing"
        EQUIPMENT = "equipment_failure", "Equipment Failure"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        RESPONDING = "responding", "Responding"
        RESOLVED = "resolved", "Resolved"
        FALSE_ALARM = "false_alarm", "False Alarm"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="sos_alerts"
    )
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sos_triggered"
    )
    location_lat = models.FloatField(null=True, blank=True)
    location_lon = models.FloatField(null=True, blank=True)
    location_description = models.CharField(max_length=200, blank=True, default="")
    alert_type = models.CharField(max_length=20, choices=AlertType.choices)
    message = models.TextField()
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.ACTIVE
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sos_resolved",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "SOS Alert"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"SOS [{self.alert_type}] — {self.station.code}"


class EscalationStep(models.Model):
    class ContactMethod(models.TextChoices):
        RADIO = "radio", "Radio"
        SAT_PHONE = "satellite_phone", "Satellite Phone"
        EMAIL = "email", "Email"
        SMS = "sms", "SMS"

    sos_alert = models.ForeignKey(
        SOSAlert, on_delete=models.CASCADE, related_name="escalation_steps"
    )
    step_number = models.IntegerField()
    contact_role = models.CharField(max_length=50)
    contact_method = models.CharField(max_length=16, choices=ContactMethod.choices)
    contacted_at = models.DateTimeField(null=True, blank=True)
    response_received = models.BooleanField(default=False)
    response_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["step_number"]

    def __str__(self) -> str:
        return f"Step {self.step_number}: {self.contact_role}"


class FieldParty(models.Model):
    class Status(models.TextChoices):
        PLANNING = "planning", "Planning"
        DEPLOYED = "deployed", "Deployed"
        RETURNING = "returning", "Returning"
        RETURNED = "returned", "Returned"
        OVERDUE = "overdue", "Overdue"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="field_parties"
    )
    name = models.CharField(max_length=200)
    leader = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="led_parties"
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="field_parties", blank=True
    )
    purpose = models.TextField()
    departure_date = models.DateTimeField()
    expected_return = models.DateTimeField()
    actual_return = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PLANNING
    )
    route_description = models.TextField(blank=True, default="")
    equipment_list = models.JSONField(default=list, blank=True)
    communication_schedule = models.TextField(
        blank=True, default="Check-in every 6 hours"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "field parties"
        ordering = ["-departure_date"]

    def __str__(self) -> str:
        return f"{self.name} ({self.status})"


class FieldCheckIn(models.Model):
    party = models.ForeignKey(
        FieldParty, on_delete=models.CASCADE, related_name="check_ins"
    )
    checked_in_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    latitude = models.FloatField()
    longitude = models.FloatField()
    altitude = models.FloatField(null=True, blank=True)
    conditions = models.TextField(blank=True, default="")
    all_members_ok = models.BooleanField(default=True)
    issues_reported = models.TextField(blank=True, default="")
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        return f"Check-in: {self.party.name} @ {self.timestamp:%H:%M}"


class GeoFence(models.Model):
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="geofences"
    )
    name = models.CharField(max_length=100)
    boundary_coordinates = models.JSONField(default=list)
    alert_on_exit = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"GeoFence: {self.name}"


class WeatherAlert(models.Model):
    class AlertType(models.TextChoices):
        BLIZZARD = "blizzard", "Blizzard"
        WHITEOUT = "whiteout", "Whiteout"
        EXTREME_COLD = "extreme_cold", "Extreme Cold"
        HIGH_WIND = "high_wind", "High Wind"
        STORM = "storm", "Storm"
        ICE = "ice", "Ice"

    class Severity(models.TextChoices):
        WATCH = "watch", "Watch"
        WARNING = "warning", "Warning"
        EMERGENCY = "emergency", "Emergency"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="weather_alerts"
    )
    alert_type = models.CharField(max_length=16, choices=AlertType.choices)
    severity = models.CharField(max_length=12, choices=Severity.choices)
    title = models.CharField(max_length=200)
    description = models.TextField()
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["-issued_at"]

    def __str__(self) -> str:
        return f"[{self.severity}] {self.title}"


class EmergencyDrill(models.Model):
    class DrillType(models.TextChoices):
        FIRE = "fire", "Fire"
        EVACUATION = "evacuation", "Evacuation"
        MEDICAL = "medical", "Medical"
        BLIZZARD = "blizzard", "Blizzard"
        SPILL = "spill", "Spill"
        COMMUNICATIONS = "communications", "Communications"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        POSTPONED = "postponed", "Postponed"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="drills"
    )
    drill_type = models.CharField(max_length=16, choices=DrillType.choices)
    scheduled_date = models.DateTimeField()
    actual_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.SCHEDULED
    )
    conducted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    participants_count = models.IntegerField(default=0)
    observations = models.TextField(blank=True, default="")
    improvements_needed = models.TextField(blank=True, default="")
    next_drill_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-scheduled_date"]

    def __str__(self) -> str:
        return f"Drill: {self.drill_type} @ {self.station.code}"


class EvacuationChecklist(models.Model):
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="evac_checklists"
    )
    name = models.CharField(max_length=200)
    checklist_items = models.JSONField(default=list)
    last_reviewed = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    version = models.IntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"
