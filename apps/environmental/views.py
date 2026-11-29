"""Environmental compliance API views."""

from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stations.models import Station

from .models import (
    ComplianceReport,
    EnvironmentalImpactLog,
    ProtectedAreaMonitoring,
    WasteRecord,
)
from .serializers import (
    ComplianceReportSerializer,
    EnvironmentalImpactLogSerializer,
    ProtectedAreaMonitoringSerializer,
    WasteRecordSerializer,
)


class WasteRecordListView(generics.ListCreateAPIView):
    serializer_class = WasteRecordSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = WasteRecord.objects.for_user(self.request.user).select_related("station")
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs

    def perform_create(self, serializer):
        serializer.save(generated_by=self.request.user)


class ImpactLogListView(generics.ListCreateAPIView):
    serializer_class = EnvironmentalImpactLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = EnvironmentalImpactLog.objects.for_user(self.request.user).select_related(
            "station"
        )
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs

    def perform_create(self, serializer):
        serializer.save(reported_by=self.request.user)


class ComplianceReportListView(generics.ListCreateAPIView):
    serializer_class = ComplianceReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ComplianceReport.objects.for_user(self.request.user).select_related(
            "station"
        )

    def perform_create(self, serializer):
        serializer.save(generated_by=self.request.user)


class AutoGenerateComplianceView(APIView):
    """Auto-aggregate waste and environmental impact metrics into a compliance report."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request) -> Response:
        station_code = request.data.get("station")
        station = (
            Station.objects.for_user(request.user).filter(code=station_code).first()
        )
        if not station:
            station = Station.objects.for_user(request.user).first()
        if not station:
            return Response(
                {"detail": "No accessible station found."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        end_date = timezone.now().date()
        start_date = end_date.replace(day=1)
        waste_summary = list(
            WasteRecord.objects.filter(
                station=station, generated_date__date__range=(start_date, end_date)
            )
            .values("waste_type", "disposal_method")
            .annotate(total_qty=Sum("quantity"), entries=Count("id"))
        )
        for row in waste_summary:
            row["total_qty"] = float(row["total_qty"] or 0)

        incidents_count = EnvironmentalImpactLog.objects.filter(
            station=station, date_occurred__date__range=(start_date, end_date)
        ).count()
        protected_checks = ProtectedAreaMonitoring.objects.filter(
            station=station, monitoring_date__range=(start_date, end_date)
        ).count()

        report = ComplianceReport.objects.create(
            station=station,
            report_type=ComplianceReport.ReportType.AUDIT,
            title=f"{station.name} Madrid Protocol Compliance Report ({end_date:%Y-%m})",
            period_start=start_date,
            period_end=end_date,
            generated_by=request.user,
            content={
                "protocol": "Antarctic Treaty Protocol on Environmental Protection",
                "waste_summary": waste_summary,
                "incident_count": incidents_count,
                "protected_area_inspections": protected_checks,
                "compliance_score": max(65, 100 - incidents_count * 5),
            },
            status=ComplianceReport.Status.REVIEW,
        )
        return Response(
            ComplianceReportSerializer(report).data, status=status.HTTP_201_CREATED
        )


class ProtectedAreaListView(generics.ListCreateAPIView):
    serializer_class = ProtectedAreaMonitoringSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ProtectedAreaMonitoring.objects.for_user(
            self.request.user
        ).select_related("station")

    def perform_create(self, serializer):
        serializer.save(observer=self.request.user)
