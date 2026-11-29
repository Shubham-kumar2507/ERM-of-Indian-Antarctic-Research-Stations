"""Safety API URL patterns."""

from django.urls import path

from . import views

app_name = "safety_api"

urlpatterns = [
    path("sos/", views.SOSListView.as_view(), name="sos-list"),
    path("sos/create/", views.SOSCreateView.as_view(), name="sos-create"),
    path("field-parties/", views.FieldPartyListView.as_view(), name="party-list"),
    path("check-in/", views.FieldCheckInCreateView.as_view(), name="checkin-create"),
    path("weather-alerts/", views.WeatherAlertListView.as_view(), name="weather-list"),
    path("drills/", views.DrillScheduleView.as_view(), name="drill-list"),
]
