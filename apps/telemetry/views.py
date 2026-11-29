"""Telemetry API views for sensor data, alerts, and dashboard aggregation."""

from __future__ import annotations

from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stations.models import _user_station_ids

from .models import Alert, Sensor, SensorReading
from .serializers import (
    AlertSerializer,
    SensorReadingIngestSerializer,
    SensorReadingSerializer,
    SensorSerializer,
)


class SensorListView(generics.ListAPIView):
    """List sensors, optionally filtered by station."""

    serializer_class = SensorSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Sensor.objects.select_related("station")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        sensor_type = self.request.query_params.get("type")
        if sensor_type:
            qs = qs.filter(sensor_type=sensor_type)
        return qs.filter(is_active=True)


class SensorReadingListView(generics.ListAPIView):
    """List readings for a sensor, with date-range filtering."""

    serializer_class = SensorReadingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = SensorReading.objects.select_related("sensor")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(sensor__station_id__in=station_ids)
        sensor_code = self.request.query_params.get("sensor")
        if sensor_code:
            qs = qs.filter(sensor__code=sensor_code)
        start = self.request.query_params.get("start")
        end = self.request.query_params.get("end")
        if start:
            qs = qs.filter(timestamp__gte=start)
        if end:
            qs = qs.filter(timestamp__lte=end)
        return qs[:1000]


class AlertListView(generics.ListAPIView):
    """List alerts with optional filters."""

    serializer_class = AlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Alert.objects.select_related("station", "sensor")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        severity = self.request.query_params.get("severity")
        if severity:
            qs = qs.filter(severity=severity)
        acked = self.request.query_params.get("acknowledged")
        if acked is not None:
            qs = qs.filter(is_acknowledged=acked.lower() == "true")
        return qs


class AlertAcknowledgeView(APIView):
    """POST to acknowledge an alert."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        station_ids = _user_station_ids(request.user)
        qs = Alert.objects.all()
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        try:
            alert = qs.get(pk=pk)
        except Alert.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        alert.is_acknowledged = True
        alert.acknowledged_by = request.user
        alert.acknowledged_at = timezone.now()
        alert.save(
            update_fields=["is_acknowledged", "acknowledged_by", "acknowledged_at"]
        )
        return Response(AlertSerializer(alert).data)


class DashboardDataView(APIView):
    """Aggregate latest readings per station for the dashboard."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        station_code = request.query_params.get("station")
        sensors = Sensor.objects.filter(is_active=True)
        station_ids = _user_station_ids(request.user)
        if station_ids is not None:
            sensors = sensors.filter(station_id__in=station_ids)
        if station_code:
            sensors = sensors.filter(station__code=station_code)

        data = []
        for sensor in sensors.select_related("station"):
            latest = sensor.readings.order_by("-timestamp").first()
            data.append(
                {
                    "sensor_code": sensor.code,
                    "sensor_name": sensor.name,
                    "sensor_type": sensor.sensor_type,
                    "station": sensor.station.code,
                    "unit": sensor.unit,
                    "value": latest.value if latest else None,
                    "timestamp": latest.timestamp.isoformat() if latest else None,
                    "min_threshold": sensor.min_threshold,
                    "max_threshold": sensor.max_threshold,
                }
            )
        return Response(data)


class SensorReadingIngestView(APIView):
    """Accept sensor readings from IoT devices via HTTP POST."""

    permission_classes = [
        permissions.AllowAny
    ]  # IoT devices use API keys in production

    def post(self, request):
        serializer = SensorReadingIngestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            sensor = Sensor.objects.get(code=d["sensor_code"], is_active=True)
        except Sensor.DoesNotExist:
            return Response(
                {"detail": f"Sensor '{d['sensor_code']}' not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        reading = SensorReading.objects.create(
            sensor=sensor,
            value=d["value"],
            timestamp=d.get("timestamp") or timezone.now(),
            quality=d.get("quality", "good"),
            raw_payload=d.get("raw_payload"),
        )
        return Response(
            SensorReadingSerializer(reading).data, status=status.HTTP_201_CREATED
        )
