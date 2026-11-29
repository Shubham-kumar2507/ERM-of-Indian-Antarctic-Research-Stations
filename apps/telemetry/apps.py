"""Django app configuration for the Telemetry application."""

from django.apps import AppConfig


class TelemetryConfig(AppConfig):
    """Configuration for the AntarcticaMS Telemetry app.

    Handles IoT sensor data ingestion, real-time monitoring,
    alerting, and time-series analysis for Antarctic research stations.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.telemetry"
    verbose_name = "Telemetry & Sensor Monitoring"

    def ready(self) -> None:
        """Import signal handlers when the app is ready."""
        # Future: import apps.telemetry.signals  # noqa: F401
