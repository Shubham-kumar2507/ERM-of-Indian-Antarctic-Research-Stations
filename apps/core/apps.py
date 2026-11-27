"""Core app configuration."""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Core application providing health checks and shared utilities."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "Core"
