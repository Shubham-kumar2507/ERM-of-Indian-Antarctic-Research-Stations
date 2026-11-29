"""Personnel HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "personnel"

urlpatterns = [
    path("", html_views.PersonnelRosterView.as_view(), name="roster"),
]
