"""Maintenance app configuration."""

from django.apps import AppConfig


class MaintenanceConfig(AppConfig):
    """Equipment asset registry, work orders, schedules, and predictive flags."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.maintenance"
    verbose_name = "Equipment & Maintenance"
