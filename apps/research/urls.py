"""Research HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "research"

urlpatterns = [
    path("", html_views.ResearchPortalView.as_view(), name="projects"),
]
