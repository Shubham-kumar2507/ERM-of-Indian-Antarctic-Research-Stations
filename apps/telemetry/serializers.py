"""DRF serializers for telemetry data."""

from rest_framework import serializers

from .models import Alert, Sensor, SensorReading


class SensorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sensor
        fields = "__all__"


class SensorReadingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SensorReading
        fields = "__all__"


class SensorReadingIngestSerializer(serializers.Serializer):
    """Accept readings from IoT devices via HTTP POST."""

    sensor_code = serializers.SlugField()
    value = serializers.FloatField()
    timestamp = serializers.DateTimeField(required=False)
    quality = serializers.ChoiceField(
        choices=SensorReading.Quality.choices, default="good"
    )
    raw_payload = serializers.JSONField(required=False, default=None)


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alert
        fields = "__all__"
