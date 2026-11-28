"""Root URL configuration for AntarcticaMS."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("stations/", include("apps.stations.urls")),
    path("", include("apps.core.urls")),
    path("api/", include("apps.core.api_urls")),
]
