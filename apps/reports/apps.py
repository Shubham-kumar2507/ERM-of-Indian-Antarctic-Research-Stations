"""Reports app configuration."""

from django.apps import AppConfig


class ReportsConfig(AppConfig):
    """Analytics, report generation (PDF/Excel/CSV), and dashboard widgets."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reports"
    verbose_name = "Reports & Analytics"
