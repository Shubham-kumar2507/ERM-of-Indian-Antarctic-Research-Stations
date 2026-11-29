"""Logistics API URL patterns."""

from django.urls import path

from . import views

app_name = "logistics_api"

urlpatterns = [
    path("expeditions/", views.ExpeditionListView.as_view(), name="expedition-list"),
    path(
        "expeditions/<int:pk>/",
        views.ExpeditionDetailView.as_view(),
        name="expedition-detail",
    ),
    path("cargo/", views.CargoManifestListView.as_view(), name="cargo-list"),
    path("shipments/", views.ShipmentScheduleListView.as_view(), name="shipment-list"),
    path("forecast/", views.SupplyForecastView.as_view(), name="forecast"),
]
