"""Environmental compliance app configuration."""

from django.apps import AppConfig


class EnvironmentalConfig(AppConfig):
    """Waste tracking, environmental impact logs, and Antarctic Treaty compliance."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.environmental"
    verbose_name = "Environmental Compliance"
