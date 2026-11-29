"""Root URL configuration for AntarcticaMS."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("stations/", include("apps.stations.urls")),
    path("", include("apps.core.urls")),
    path("api/", include("apps.core.api_urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("telemetry/", include("apps.telemetry.urls")),
    path("inventory/", include("apps.inventory.urls")),
    path("logistics/", include("apps.logistics.urls")),
    path("personnel/", include("apps.personnel.urls")),
    path("medical/", include("apps.health.urls")),
    path("safety/", include("apps.safety.urls")),
    path("research/", include("apps.research.urls")),
    path("maintenance/", include("apps.maintenance.urls")),
    path("environmental/", include("apps.environmental.urls")),
    path("messaging/", include("apps.messaging.urls")),
    path("reports/", include("apps.reports.urls")),
]
