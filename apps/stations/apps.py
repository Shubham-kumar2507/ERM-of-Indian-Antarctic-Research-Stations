"""Stations app configuration."""

from django.apps import AppConfig


class StationsConfig(AppConfig):
    """Station configuration and station-scoped model base."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.stations"
    verbose_name = "Stations"
