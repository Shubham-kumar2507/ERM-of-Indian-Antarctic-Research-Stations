"""Core views — health check and landing page."""

from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.views import View

logger = logging.getLogger(__name__)


class HealthCheckView(View):
    """
    Health endpoint that checks database connectivity.

    Returns 200 with JSON payload when healthy, 503 otherwise.
    Also renders an HTML page when Accept header prefers text/html.
    """

    def get(self, request: Any) -> JsonResponse:
        """Check database and return health status."""
        checks: dict[str, Any] = {
            "mode": settings.STATION_MODE,
            "database": self._check_database(),
            "cache": self._check_cache(),
        }
        healthy = all(
            v.get("status") == "ok" if isinstance(v, dict) else True
            for v in checks.values()
        )
        status_code = 200 if healthy else 503

        # Return HTML if the browser asks for it
        accept = request.META.get("HTTP_ACCEPT", "")
        if "text/html" in accept:
            return render(
                request,
                "health.html",
                {"checks": checks, "healthy": healthy},
                status=status_code,
            )

        return JsonResponse(
            {"status": "healthy" if healthy else "unhealthy", "checks": checks},
            status=status_code,
        )

    def _check_database(self) -> dict[str, str]:
        """Verify database connection."""
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            return {"status": "ok"}
        except Exception as exc:
            logger.exception("Database health check failed")
            return {"status": "error", "detail": str(exc)}

    def _check_cache(self) -> dict[str, str]:
        """Verify the configured cache backend."""
        try:
            from django.core.cache import cache

            cache.set("_health_check", "1", timeout=5)
            value = cache.get("_health_check")
            if value == "1":
                return {"status": "ok"}
            return {"status": "error", "detail": "Cache read-back mismatch"}
        except Exception as exc:
            logger.exception("Cache health check failed")
            return {"status": "error", "detail": str(exc)}


class LandingView(View):
    """Simple landing page showing system mode."""

    def get(self, request: Any) -> Any:
        """Render landing page."""
        return render(
            request,
            "landing.html",
            {"mode": settings.STATION_MODE},
        )
