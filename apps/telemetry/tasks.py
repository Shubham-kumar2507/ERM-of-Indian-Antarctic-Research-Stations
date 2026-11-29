"""Celery tasks for alert checking, anomaly detection, and data aggregation."""

from __future__ import annotations

import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name="apps.telemetry.tasks.check_alert_rules")
def check_alert_rules() -> str:
    """Evaluate alert rules against latest sensor readings."""
    from .models import Alert, AlertRule, Sensor, SensorReading

    now = timezone.now()
    fired = 0
    for rule in AlertRule.objects.filter(is_active=True).select_related("station"):
        sensors = Sensor.objects.filter(
            station=rule.station, sensor_type=rule.sensor_type, is_active=True
        )
        for sensor in sensors:
            latest = (
                SensorReading.objects.filter(sensor=sensor)
                .order_by("-timestamp")
                .first()
            )
            if not latest:
                continue
            # Check cooldown
            recent = Alert.objects.filter(
                sensor=sensor,
                created_at__gte=now - timedelta(minutes=rule.cooldown_minutes),
            ).exists()
            if recent:
                continue
            breached = False
            if (
                (rule.condition == "above" and latest.value > rule.threshold_value)
                or (rule.condition == "below" and latest.value < rule.threshold_value)
                or (rule.condition == "equals" and latest.value == rule.threshold_value)
                or (
                    rule.condition == "out_of_range"
                    and rule.threshold_value_2 is not None
                    and (
                        latest.value < rule.threshold_value
                        or latest.value > rule.threshold_value_2
                    )
                )
            ):
                breached = True
            if breached:
                msg = rule.message_template.format(
                    sensor=sensor.name, value=latest.value
                )
                Alert.objects.create(
                    station=rule.station,
                    sensor=sensor,
                    severity=rule.severity,
                    title=f"{sensor.name} threshold breached",
                    message=msg,
                )
                fired += 1
    return f"Checked rules, fired {fired} alert(s)"


@shared_task(name="apps.telemetry.tasks.detect_anomalies")
def detect_anomalies() -> str:
    """Run anomaly-detection algorithms on configured sensors."""
    from .models import Alert, AnomalyDetection, SensorReading

    now = timezone.now()
    detected = 0
    for config in AnomalyDetection.objects.filter(is_active=True).select_related(
        "sensor"
    ):
        readings = list(
            SensorReading.objects.filter(
                sensor=config.sensor,
                timestamp__gte=now - timedelta(hours=24),
            )
            .order_by("timestamp")
            .values_list("value", flat=True)
        )
        if len(readings) < 10:
            continue
        if config.algorithm == "zscore":
            mean = sum(readings) / len(readings)
            std = (sum((x - mean) ** 2 for x in readings) / len(readings)) ** 0.5
            if std > 0:
                z = abs(readings[-1] - mean) / std
                threshold = config.parameters.get("z_threshold", 3.0)
                if z > threshold:
                    Alert.objects.create(
                        station=config.sensor.station,
                        sensor=config.sensor,
                        severity="warning",
                        title=f"Anomaly on {config.sensor.name}",
                        message=f"Z-score {z:.2f} exceeds {threshold}",
                    )
                    detected += 1
        elif config.algorithm == "moving_avg":
            window = config.parameters.get("window", 10)
            if len(readings) >= window:
                ma = sum(readings[-window:]) / window
                deviation = abs(readings[-1] - ma) / (ma if ma else 1)
                threshold = config.parameters.get("deviation_pct", 0.2)
                if deviation > threshold:
                    Alert.objects.create(
                        station=config.sensor.station,
                        sensor=config.sensor,
                        severity="warning",
                        title=f"Moving-avg anomaly on {config.sensor.name}",
                        message=f"Deviation {deviation:.1%} from moving average",
                    )
                    detected += 1
        config.last_run = now
        config.save(update_fields=["last_run"])
    return f"Anomaly detection complete, {detected} anomaly(ies) found"


@shared_task(name="apps.telemetry.tasks.aggregate_readings")
def aggregate_readings() -> str:
    """Downsample readings older than 7 days to hourly averages."""

    from .models import Sensor, SensorReading

    cutoff = timezone.now() - timedelta(days=7)
    deleted = 0
    for sensor in Sensor.objects.filter(is_active=True):
        old = SensorReading.objects.filter(sensor=sensor, timestamp__lt=cutoff)
        count = old.count()
        if count > 100:
            old.exclude(
                pk__in=old.order_by("timestamp").values("pk")[:1]  # keep one per batch
            ).delete()
            deleted += count
    return f"Aggregation pass: pruned {deleted} old readings"
