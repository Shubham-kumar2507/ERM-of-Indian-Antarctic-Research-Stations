"""Personnel models — expedition members, duty rosters, certifications."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.fields import EncryptedCharField
from apps.stations.models import StationScopedQuerySet


class ExpeditionMember(models.Model):
    class TeamType(models.TextChoices):
        SUMMER = "summer", "Summer Team"
        WINTERING = "wintering", "Wintering Team"
        TRANSIT = "transit", "Transit"

    class BloodGroup(models.TextChoices):
        A_POS = "A+", "A+"
        A_NEG = "A-", "A-"
        B_POS = "B+", "B+"
        B_NEG = "B-", "B-"
        O_POS = "O+", "O+"
        O_NEG = "O-", "O-"
        AB_POS = "AB+", "AB+"
        AB_NEG = "AB-", "AB-"

    class HandoverStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        NOT_APPLICABLE = "not_applicable", "Not Applicable"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="expedition_profile",
    )
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="members"
    )
    team_type = models.CharField(max_length=12, choices=TeamType.choices)
    designation = models.CharField(max_length=100)
    department = models.CharField(max_length=100, blank=True, default="")
    specializations = models.JSONField(default=list, blank=True)
    date_of_arrival = models.DateField(null=True, blank=True)
    date_of_departure = models.DateField(null=True, blank=True)
    expected_departure = models.DateField(null=True, blank=True)
    accommodation_details = models.CharField(max_length=200, blank=True, default="")
    emergency_contact_name = models.CharField(max_length=150, blank=True, default="")
    emergency_contact_phone = models.CharField(max_length=20, blank=True, default="")
    blood_group = models.CharField(
        max_length=4, choices=BloodGroup.choices, blank=True, default=""
    )
    nationality = models.CharField(max_length=50, default="Indian")
    passport_number = EncryptedCharField(max_length=255, blank=True, default="")
    is_currently_present = models.BooleanField(default=True)
    handover_status = models.CharField(
        max_length=16,
        choices=HandoverStatus.choices,
        default=HandoverStatus.NOT_APPLICABLE,
    )
    handover_notes = models.TextField(blank=True, default="")
    photo = models.ImageField(upload_to="personnel/photos/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["station", "designation"]

    def __str__(self) -> str:
        return f"{self.user.get_full_name() or self.user.username} — {self.designation}"


class DutyRoster(models.Model):
    class Shift(models.TextChoices):
        DAY = "day", "Day"
        NIGHT = "night", "Night"
        STANDBY = "standby", "Standby"
        OFF = "off", "Off"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="duty_rosters"
    )
    member = models.ForeignKey(
        ExpeditionMember, on_delete=models.CASCADE, related_name="duties"
    )
    date = models.DateField()
    shift = models.CharField(max_length=10, choices=Shift.choices)
    duty_type = models.CharField(max_length=100, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "shift"]
        unique_together = ["member", "date"]

    def __str__(self) -> str:
        return f"{self.member} — {self.date} {self.shift}"


class SkillCertification(models.Model):
    member = models.ForeignKey(
        ExpeditionMember, on_delete=models.CASCADE, related_name="certifications"
    )
    skill_name = models.CharField(max_length=200)
    certification_body = models.CharField(max_length=200, blank=True, default="")
    issued_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    certificate_number = models.CharField(max_length=64, blank=True, default="")
    is_valid = models.BooleanField(default=True)
    document = models.FileField(upload_to="personnel/certs/", null=True, blank=True)

    class Meta:
        ordering = ["-issued_date"]

    def __str__(self) -> str:
        return f"{self.skill_name} — {self.member}"
