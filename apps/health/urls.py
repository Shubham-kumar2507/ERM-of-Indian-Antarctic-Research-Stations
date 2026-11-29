"""Health & Telemedicine HTML URL patterns."""

from django.urls import path

from . import html_views

app_name = "health"

urlpatterns = [
    path(
        "", html_views.TeleConsultationDashboardView.as_view(), name="teleconsultation"
    ),
]
