"""Role checks shared by views, DRF APIs, and administrative interfaces."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import permissions

from .models import Role


def user_has_role(user: Any, *roles: str) -> bool:
    """Return whether an authenticated user has one of the requested roles."""
    if not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    try:
        user_role = user.profile.role
    except (AttributeError, ObjectDoesNotExist):
        return False
    return user_role == Role.HQ_ADMIN or user_role in roles


class IsMedicalStaff(permissions.BasePermission):
    """Restrict confidential medical data to doctors, station leaders, and HQ admins."""

    def has_permission(self, request, view) -> bool:
        return user_has_role(
            request.user, Role.DOCTOR, Role.STATION_LEADER, Role.HQ_ADMIN
        )


class HasOperationalRole(permissions.BasePermission):
    """Require an authenticated user with any valid AntarcticaMS profile role."""

    def has_permission(self, request, view) -> bool:
        return user_has_role(request.user, *Role.values)
