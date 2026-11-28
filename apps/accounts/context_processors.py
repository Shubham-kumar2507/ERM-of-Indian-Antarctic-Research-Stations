"""Template context for account role display."""

from __future__ import annotations

from typing import Any

from django.http import HttpRequest


def account_role(request: HttpRequest) -> dict[str, Any]:
    """Expose the current user's role without failing for unprofiled users."""
    user = request.user
    if not user.is_authenticated:
        return {"ACCOUNT_ROLE": ""}
    try:
        return {"ACCOUNT_ROLE": user.profile.get_role_display()}
    except AttributeError:
        return {"ACCOUNT_ROLE": ""}
