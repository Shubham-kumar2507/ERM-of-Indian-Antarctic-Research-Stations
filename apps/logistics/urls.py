"""Logistics HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "logistics"

urlpatterns = [
    path("", html_views.ExpeditionsDashboardView.as_view(), name="expeditions"),
]
