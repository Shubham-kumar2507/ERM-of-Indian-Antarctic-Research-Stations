"""Management command to run the Mosquitto MQTT telemetry subscriber."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.telemetry.mqtt_client import start_mqtt_listener


class Command(BaseCommand):
    """Listen for incoming MQTT sensor packets and persist SensorReading rows."""

    help = "Run the AntarcticaMS MQTT telemetry subscriber loop."

    def handle(self, *args: object, **options: object) -> None:
        self.stdout.write(self.style.SUCCESS("Starting MQTT telemetry listener..."))
        start_mqtt_listener()
