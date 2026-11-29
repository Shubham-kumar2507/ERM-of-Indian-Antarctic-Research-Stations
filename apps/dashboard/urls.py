"""Dashboard URL patterns."""

from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.MissionControlView.as_view(), name="mission_control"),
    path("energy/", views.EnergyDashboardView.as_view(), name="energy"),
    path("digital-twin/", views.DigitalTwinView.as_view(), name="digital_twin"),
    path("ticker/", views.TickerPartialView.as_view(), name="ticker"),
]
