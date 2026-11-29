"""Station configuration, buildings, zones, and station-scoped model primitives."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from django.db import models


def _user_station_ids(user: Any) -> list[int] | None:
    """Return station IDs for a user, None for HQ-wide access, or [] for none."""
    if not getattr(user, "is_authenticated", False):
        return []
    if getattr(user, "is_superuser", False):
        return None
    try:
        profile = user.profile
    except (AttributeError, ObjectDoesNotExist):
        return []
    if profile.role == "hq_admin" or (
        profile.role in ("viewer", "logistics") and profile.station_id is None
    ):
        return None
    if profile.station_id is None:
        return []
    return [profile.station_id]


class StationQuerySet(models.QuerySet):
    """Station records filterable by the requesting account's assignment."""

    def for_user(self, user: Any) -> StationQuerySet:
        station_ids = _user_station_ids(user)
        if station_ids is None:
            return self
        return self.filter(pk__in=station_ids)


class Station(models.Model):
    """A configurable research station; adding one requires no code changes."""

    class StationType(models.TextChoices):
        PERMANENT = "permanent", "Permanent"
        SEASONAL = "seasonal", "Seasonal"
        FIELD_CAMP = "field_camp", "Field Camp"

    class OperationalStatus(models.TextChoices):
        OPERATIONAL = "operational", "Operational"
        LIMITED = "limited", "Limited Operations"
        STANDBY = "standby", "Standby"
        CLOSED = "closed", "Closed for Season"

    code = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    elevation = models.FloatField(
        null=True, blank=True, help_text="Elevation in metres"
    )
    timezone = models.CharField(max_length=64, default="UTC")
    description = models.TextField(blank=True, default="")
    station_type = models.CharField(
        max_length=32, choices=StationType.choices, default=StationType.PERMANENT
    )
    max_capacity = models.IntegerField(
        default=25, help_text="Maximum personnel capacity"
    )
    current_occupancy = models.IntegerField(default=0)
    has_solar = models.BooleanField(default=False)
    has_wind = models.BooleanField(default=False)
    diesel_capacity_liters = models.FloatField(
        default=0, help_text="Total diesel storage capacity"
    )
    satellite_link_type = models.CharField(max_length=64, blank=True, default="")
    bandwidth_kbps = models.IntegerField(
        default=0, help_text="Available bandwidth in kbps"
    )
    operational_status = models.CharField(
        max_length=32,
        choices=OperationalStatus.choices,
        default=OperationalStatus.OPERATIONAL,
    )
    last_supply_date = models.DateField(null=True, blank=True)
    next_supply_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationQuerySet.as_manager()

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class StationScopedQuerySet(models.QuerySet):
    """Queryset helper that always offers explicit user-scoped access."""

    def for_user(self, user: Any) -> StationScopedQuerySet:
        station_ids = _user_station_ids(user)
        if station_ids is None:
            return self
        return self.filter(station_id__in=station_ids)


class StationScopedModel(models.Model):
    """Abstract base for future domain records that belong to one station."""

    station = models.ForeignKey(
        Station,
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        abstract = True


class Building(models.Model):
    """Physical building or module within a research station."""

    class BuildingType(models.TextChoices):
        RESIDENTIAL = "residential", "Residential"
        LABORATORY = "laboratory", "Laboratory"
        POWER_PLANT = "power_plant", "Power Plant"
        STORAGE = "storage", "Storage"
        COMMUNICATION = "communication", "Communication"
        MEDICAL = "medical", "Medical Bay"
        KITCHEN = "kitchen", "Kitchen / Mess"
        RECREATION = "recreation", "Recreation"
        GARAGE = "garage", "Vehicle Garage"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPERATIONAL = "operational", "Operational"
        MAINTENANCE = "under_maintenance", "Under Maintenance"
        DAMAGED = "damaged", "Damaged"
        DECOMMISSIONED = "decommissioned", "Decommissioned"

    station = models.ForeignKey(
        Station, on_delete=models.CASCADE, related_name="buildings"
    )
    name = models.CharField(max_length=120)
    building_type = models.CharField(max_length=24, choices=BuildingType.choices)
    floor_area_sqm = models.FloatField(null=True, blank=True)
    capacity = models.IntegerField(default=0)
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.OPERATIONAL
    )
    temperature_zone = models.CharField(max_length=64, blank=True, default="heated")
    has_heating = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["station", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.station.code})"


class Zone(models.Model):
    """Operational or restricted area inside a research station."""

    class ZoneType(models.TextChoices):
        OPERATIONS = "operations", "Operations"
        SCIENCE = "science", "Science"
        LIVING = "living", "Living"
        STORAGE = "storage", "Storage"
        RESTRICTED = "restricted", "Restricted"
        OUTDOOR = "outdoor", "Outdoor Perimeter"

    station = models.ForeignKey(Station, on_delete=models.CASCADE, related_name="zones")
    name = models.CharField(max_length=120)
    zone_type = models.CharField(max_length=24, choices=ZoneType.choices)
    description = models.TextField(blank=True, default="")
    is_restricted = models.BooleanField(default=False)
    access_roles = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["station", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.station.code})"
