"""Telemetry HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "telemetry"

urlpatterns = [
    path("", html_views.SensorDashboardView.as_view(), name="dashboard"),
    path("alerts/", html_views.AlertCenterView.as_view(), name="alerts"),
    path(
        "alerts/<int:pk>/acknowledge/",
        html_views.AcknowledgeAlertView.as_view(),
        name="acknowledge",
    ),
]
