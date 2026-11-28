"""Station configuration and reusable station-scoped model primitives."""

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
        profile.role == "viewer" and profile.station_id is None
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

    code = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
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
