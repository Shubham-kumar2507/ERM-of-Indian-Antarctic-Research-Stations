"""IoT sensor data, alerting, and anomaly-detection models."""

from __future__ import annotations

from django.conf import settings
from django.db import models


class SensorType(models.TextChoices):
    TEMPERATURE = "temperature", "Temperature (°C)"
    WIND_SPEED = "wind_speed", "Wind Speed (km/h)"
    WIND_CHILL = "wind_chill", "Wind Chill (°C)"
    HUMIDITY = "humidity", "Humidity (%)"
    PRESSURE = "pressure", "Pressure (hPa)"
    POWER_LOAD = "power_load", "Power Load (kW)"
    FUEL_LEVEL = "fuel_level", "Fuel Level (%)"
    WATER_LEVEL = "water_level", "Water Level (%)"
    SNOW_MELT = "snow_melt", "Snow Melt Supply (L)"
    SOLAR_OUTPUT = "solar_output", "Solar Output (kW)"
    WIND_OUTPUT = "wind_output", "Wind Output (kW)"
    DIESEL_OUTPUT = "diesel_output", "Diesel Output (kW)"
    GENERATOR_HEALTH = "generator_health", "Generator Health (%)"
    BUILDING_TEMP = "building_temp", "Building Temp (°C)"
    VISIBILITY = "visibility", "Visibility (m)"
    UV_INDEX = "uv_index", "UV Index"
    CUSTOM = "custom", "Custom"


class Sensor(models.Model):
    """A physical or virtual sensor deployed at a station."""

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="sensors"
    )
    code = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=120)
    sensor_type = models.CharField(max_length=32, choices=SensorType.choices)
    unit = models.CharField(max_length=20, default="")
    location_description = models.CharField(max_length=200, blank=True, default="")
    min_threshold = models.FloatField(null=True, blank=True)
    max_threshold = models.FloatField(null=True, blank=True)
    critical_min = models.FloatField(null=True, blank=True)
    critical_max = models.FloatField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["station", "sensor_type", "code"]

    def __str__(self) -> str:
        return f"{self.code} ({self.get_sensor_type_display()})"


class SensorReading(models.Model):
    """A single time-stamped value from a sensor."""

    class Quality(models.TextChoices):
        GOOD = "good", "Good"
        SUSPECT = "suspect", "Suspect"
        BAD = "bad", "Bad"

    sensor = models.ForeignKey(
        Sensor, on_delete=models.CASCADE, related_name="readings"
    )
    value = models.FloatField()
    timestamp = models.DateTimeField(db_index=True)
    quality = models.CharField(
        max_length=10, choices=Quality.choices, default=Quality.GOOD
    )
    raw_payload = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["sensor", "timestamp"]),
            models.Index(fields=["timestamp"]),
        ]

    def __str__(self) -> str:
        return f"{self.sensor.code}: {self.value} @ {self.timestamp:%Y-%m-%d %H:%M}"


class AlertSeverity(models.TextChoices):
    INFO = "info", "Info"
    WARNING = "warning", "Warning"
    CRITICAL = "critical", "Critical"


class Alert(models.Model):
    """An alert raised by threshold breach, anomaly, or manual trigger."""

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="alerts"
    )
    sensor = models.ForeignKey(
        Sensor, on_delete=models.SET_NULL, null=True, blank=True, related_name="alerts"
    )
    severity = models.CharField(max_length=10, choices=AlertSeverity.choices)
    title = models.CharField(max_length=200)
    message = models.TextField(blank=True, default="")
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="acknowledged_alerts",
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    auto_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["station", "severity", "is_acknowledged"]),
        ]

    def __str__(self) -> str:
        return f"[{self.severity}] {self.title}"


class AlertRule(models.Model):
    """Configurable rule that generates alerts from sensor readings."""

    class Condition(models.TextChoices):
        ABOVE = "above", "Above"
        BELOW = "below", "Below"
        EQUALS = "equals", "Equals"
        OUT_OF_RANGE = "out_of_range", "Out of Range"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="alert_rules"
    )
    sensor_type = models.CharField(max_length=32, choices=SensorType.choices)
    condition = models.CharField(max_length=16, choices=Condition.choices)
    threshold_value = models.FloatField()
    threshold_value_2 = models.FloatField(
        null=True, blank=True, help_text="Second bound for out-of-range"
    )
    severity = models.CharField(max_length=10, choices=AlertSeverity.choices)
    message_template = models.CharField(
        max_length=300,
        default="{sensor} reading {value} breached threshold",
    )
    cooldown_minutes = models.IntegerField(default=15)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["station", "sensor_type"]

    def __str__(self) -> str:
        return f"Rule: {self.sensor_type} {self.condition} {self.threshold_value}"


class AnomalyDetection(models.Model):
    """Configuration for anomaly-detection algorithms on a sensor."""

    class Algorithm(models.TextChoices):
        ZSCORE = "zscore", "Z-Score"
        MOVING_AVG = "moving_avg", "Moving Average"
        ISOLATION_FOREST = "isolation_forest", "Isolation Forest"

    sensor = models.ForeignKey(
        Sensor, on_delete=models.CASCADE, related_name="anomaly_configs"
    )
    algorithm = models.CharField(max_length=20, choices=Algorithm.choices)
    parameters = models.JSONField(default=dict, blank=True)
    last_run = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sensor"]

    def __str__(self) -> str:
        return f"{self.sensor.code} — {self.get_algorithm_display()}"
