"""Station configuration URL patterns."""

from django.urls import path

from .views import StationCreateView, StationListView

app_name = "stations"

urlpatterns = [
    path("", StationListView.as_view(), name="list"),
    path("new/", StationCreateView.as_view(), name="create"),
]
