"""Role checks shared by views and administrative interfaces."""

from __future__ import annotations

from typing import Any

from django.core.exceptions import ObjectDoesNotExist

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
