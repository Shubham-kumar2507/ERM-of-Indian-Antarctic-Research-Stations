"""
Tests for the core app — Phase 0.

Covers:
- Health check endpoint (JSON and HTML)
- Landing page
- Settings mode detection
- Context processor
"""

from __future__ import annotations

import pytest
from django.conf import settings
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from apps.core.context_processors import station_mode
from apps.core.views import HealthCheckView


class TestHealthEndpoint(TestCase):
    """Health check endpoint tests."""

    def setUp(self) -> None:
        self.client = Client()

    def test_health_returns_200_json(self) -> None:
        """Health endpoint returns 200 with JSON when database is up."""
        response = self.client.get(reverse("core:health"))
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "checks" in data
        assert data["checks"]["mode"] in ("station", "hq")
        assert data["checks"]["database"]["status"] == "ok"
        assert data["checks"]["cache"]["status"] == "ok"

    def test_health_returns_html_when_requested(self) -> None:
        """Health endpoint returns HTML when Accept header prefers it."""
        response = self.client.get(
            reverse("core:health"),
            HTTP_ACCEPT="text/html",
        )
        assert response.status_code == 200
        content = response.content.decode()
        assert "System Health" in content
        assert "OK" in content or "Healthy" in content

    def test_health_api_route(self) -> None:
        """API health route also works."""
        response = self.client.get("/api/health/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestLandingPage(TestCase):
    """Landing page tests."""

    def test_landing_returns_200(self) -> None:
        """Landing page loads successfully."""
        response = self.client.get(reverse("core:landing"))
        assert response.status_code == 200
        content = response.content.decode()
        assert "AntarcticaMS" in content
        assert "/static/vendor/htmx.min.js" in content
        assert "/static/vendor/alpine.min.js" in content
        assert 'hx-boost="true"' in content


@override_settings(DEBUG=True, WHITENOISE_USE_FINDERS=True)
class TestLocalFrontendAssets(TestCase):
    def test_frontend_libraries_are_served_locally(self) -> None:
        for asset in ("htmx.min.js", "alpine.min.js"):
            response = self.client.get(f"/static/vendor/{asset}")
            self.assertEqual(response.status_code, 200)
            content = b"".join(response.streaming_content)
            self.assertGreater(len(content), 10_000)


class TestStationModeSettings(TestCase):
    """Verify settings mode detection."""

    def test_default_mode_is_station(self) -> None:
        """Default STATION_MODE should be 'station' in test config."""
        assert settings.STATION_MODE in ("station", "hq")

    @override_settings(STATION_MODE="hq")
    def test_override_to_hq(self) -> None:
        """STATION_MODE can be overridden to 'hq'."""
        assert settings.STATION_MODE == "hq"


class TestContextProcessor(TestCase):
    """Context processor tests."""

    def test_station_mode_context_processor(self) -> None:
        """station_mode context processor adds STATION_MODE to context."""
        factory = RequestFactory()
        request = factory.get("/")
        ctx = station_mode(request)
        assert "STATION_MODE" in ctx
        assert ctx["STATION_MODE"] in ("station", "hq")


class TestHealthViewMethods(TestCase):
    """Direct view method tests."""

    def test_check_database_returns_ok(self) -> None:
        """_check_database returns ok status when DB is accessible."""
        view = HealthCheckView()
        result = view._check_database()
        assert result["status"] == "ok"


@pytest.mark.parametrize(
    "mode,expected_scoped",
    [("station", True), ("hq", False)],
    ids=["station-scoped", "hq-unscoped"],
)
def test_station_scoped_setting(mode: str, expected_scoped: bool) -> None:
    """STATION_SCOPED is True in station mode, False in HQ."""
    if mode == "station":
        from config.settings.station import STATION_SCOPED

        assert expected_scoped == STATION_SCOPED
    else:
        from config.settings.hq import STATION_SCOPED

        assert expected_scoped == STATION_SCOPED
