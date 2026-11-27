"""Context processors for the core app."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.http import HttpRequest


def station_mode(request: HttpRequest) -> dict[str, Any]:
    """Add STATION_MODE to every template context."""
    return {
        "STATION_MODE": getattr(settings, "STATION_MODE", "station"),
    }
