"""MQTT subscriber that creates SensorReadings from MQTT messages."""

from __future__ import annotations

import json
import logging
import os

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


def on_connect(client, userdata, flags, rc, properties=None):
    """Subscribe to sensor topics on successful connection."""
    logger.info("MQTT connected with code %s", rc)
    client.subscribe("antarctic/+/sensors/#")


def on_message(client, userdata, msg):
    """Parse incoming MQTT messages and create SensorReading records."""
    import django

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.station")
    django.setup()

    from .models import Sensor, SensorReading

    try:
        payload = json.loads(msg.payload.decode())
        sensor_code = payload.get("sensor_code") or msg.topic.split("/")[-1]
        value = float(payload["value"])
        ts = payload.get("timestamp")
        timestamp = timezone.now() if not ts else timezone.datetime.fromisoformat(ts)

        try:
            sensor = Sensor.objects.get(code=sensor_code, is_active=True)
        except Sensor.DoesNotExist:
            logger.warning("Unknown sensor: %s", sensor_code)
            return

        SensorReading.objects.create(
            sensor=sensor,
            value=value,
            timestamp=timestamp,
            quality=payload.get("quality", "good"),
            raw_payload=payload,
        )
        logger.debug("Recorded reading for %s: %s", sensor_code, value)
    except Exception:
        logger.exception("Failed to process MQTT message on %s", msg.topic)


def start_mqtt_listener():
    """Start the MQTT listener (call from a management command)."""
    import paho.mqtt.client as mqtt

    host = getattr(settings, "MQTT_BROKER_HOST", "localhost")
    port = getattr(settings, "MQTT_BROKER_PORT", 1883)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(host, port, 60)
    logger.info("Starting MQTT loop on %s:%s", host, port)
    client.loop_forever()
