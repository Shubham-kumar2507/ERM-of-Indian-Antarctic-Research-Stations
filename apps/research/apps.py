"""Research app configuration."""

from django.apps import AppConfig


class ResearchConfig(AppConfig):
    """Scientific research projects, samples, datasets, and publications."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.research"
    verbose_name = "Research"
