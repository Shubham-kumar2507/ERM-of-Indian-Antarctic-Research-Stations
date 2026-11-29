"""Personnel API URL patterns."""

from django.urls import path

from . import views

app_name = "personnel_api"

urlpatterns = [
    path("roster/", views.RosterListView.as_view(), name="roster-list"),
    path("roster/<int:pk>/", views.RosterDetailView.as_view(), name="roster-detail"),
    path("duties/", views.DutyRosterListView.as_view(), name="duty-list"),
]
