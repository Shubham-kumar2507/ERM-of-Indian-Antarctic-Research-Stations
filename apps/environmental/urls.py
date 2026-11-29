"""Environmental HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "environmental"

urlpatterns = [
    path("", html_views.WasteLogView.as_view(), name="waste"),
    path(
        "compliance/", html_views.ComplianceDashboardView.as_view(), name="compliance"
    ),
]
