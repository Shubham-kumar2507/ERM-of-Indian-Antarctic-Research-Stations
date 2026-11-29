"""Telemetry API URL patterns."""

from django.urls import path

from . import views

app_name = "telemetry_api"

urlpatterns = [
    path("sensors/", views.SensorListView.as_view(), name="sensor-list"),
    path("readings/", views.SensorReadingListView.as_view(), name="reading-list"),
    path(
        "readings/ingest/",
        views.SensorReadingIngestView.as_view(),
        name="reading-ingest",
    ),
    path("alerts/", views.AlertListView.as_view(), name="alert-list"),
    path(
        "alerts/<int:pk>/acknowledge/",
        views.AlertAcknowledgeView.as_view(),
        name="alert-acknowledge",
    ),
    path("dashboard-data/", views.DashboardDataView.as_view(), name="dashboard-data"),
]
