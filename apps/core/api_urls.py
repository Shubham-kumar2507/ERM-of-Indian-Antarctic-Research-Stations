"""Core API URL routing mounting all platform REST endpoints."""

from django.urls import include, path

from .api_views import (
    DigitalTwinView,
    FuelForecastView,
    NLQueryView,
    PowerSummaryView,
    PredictiveAlertsView,
    StationSummaryView,
)
from .views import HealthCheckView

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="api-health"),
    # AI & Digital Twin endpoints
    path("ai/query/", NLQueryView.as_view(), name="api-ai-query"),
    path(
        "ai/predictive-alerts/",
        PredictiveAlertsView.as_view(),
        name="api-predictive-alerts",
    ),
    path(
        "ai/station-summary/", StationSummaryView.as_view(), name="api-station-summary"
    ),
    path(
        "ai/station-summary/<slug:code>/",
        StationSummaryView.as_view(),
        name="api-station-summary-code",
    ),
    path("ai/fuel-forecast/", FuelForecastView.as_view(), name="api-fuel-forecast"),
    path(
        "ai/fuel-forecast/<slug:code>/",
        FuelForecastView.as_view(),
        name="api-fuel-forecast-code",
    ),
    path("ai/power-summary/", PowerSummaryView.as_view(), name="api-power-summary"),
    path("ai/digital-twin/", DigitalTwinView.as_view(), name="api-digital-twin"),
    path(
        "ai/digital-twin/<slug:code>/",
        DigitalTwinView.as_view(),
        name="api-digital-twin-code",
    ),
    # Domain API routes
    path("telemetry/", include("apps.telemetry.api_urls")),
    path("inventory/", include("apps.inventory.api_urls")),
    path("logistics/", include("apps.logistics.api_urls")),
    path("personnel/", include("apps.personnel.api_urls")),
    path("health-medical/", include("apps.health.api_urls")),
    path("safety/", include("apps.safety.api_urls")),
    path("research/", include("apps.research.api_urls")),
    path("maintenance/", include("apps.maintenance.api_urls")),
    path("environmental/", include("apps.environmental.api_urls")),
    path("messaging/", include("apps.messaging.api_urls")),
    path("reports/", include("apps.reports.api_urls")),
]
