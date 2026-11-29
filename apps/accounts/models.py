"""Account profiles, application roles, and write audit events."""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Role(models.TextChoices):
    """Roles supported by the station and HQ applications."""

    STATION_LEADER = "station_leader", "Station Leader"
    ENGINEER = "engineer", "Engineer"
    DOCTOR = "doctor", "Doctor"
    SCIENTIST = "scientist", "Scientist"
    LOGISTICS = "logistics", "Logistics Officer"
    HQ_ADMIN = "hq_admin", "HQ Admin"
    VIEWER = "viewer", "Viewer"


class AccountProfile(models.Model):
    """Station assignment and application role for a Django user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=32, choices=Role.choices)
    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.PROTECT,
        related_name="account_profiles",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "account profile"
        verbose_name_plural = "account profiles"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="accounts_profile_role_valid",
            )
        ]

    def __str__(self) -> str:
        return f"{self.user} — {self.get_role_display()}"

    def clean(self) -> None:
        """Require a station assignment for station-operational roles."""
        super().clean()
        station_roles = {
            Role.STATION_LEADER,
            Role.ENGINEER,
            Role.DOCTOR,
            Role.SCIENTIST,
        }
        if self.role in station_roles and self.station_id is None:
            raise ValidationError({"station": "A station is required for this role."})
        if self.role == Role.HQ_ADMIN and self.station_id is not None:
            raise ValidationError(
                {"station": "HQ Admin accounts are not station-bound."}
            )


class AuditEvent(models.Model):
    """Metadata-only record of a model create, update, delete, or relation edit."""

    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        DELETE = "delete", "Delete"
        RELATION_UPDATE = "relation_update", "Relation update"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="audit_events",
        null=True,
        blank=True,
    )
    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.SET_NULL,
        related_name="audit_events",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=16, choices=Action.choices)
    model_label = models.CharField(max_length=100)
    object_id = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("model_label", "object_id"))]

    def __str__(self) -> str:
        return f"{self.action}: {self.model_label}#{self.object_id}"
