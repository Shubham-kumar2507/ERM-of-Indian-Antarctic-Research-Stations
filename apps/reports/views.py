"""Reports API views and instant export endpoints."""

from django.core.files.base import ContentFile
from django.http import HttpResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stations.models import Station

from .generators import ReportGenerator
from .models import DashboardWidget, GeneratedReport, ReportTemplate
from .serializers import (
    DashboardWidgetSerializer,
    GeneratedReportSerializer,
    ReportTemplateSerializer,
)


class ReportTemplateListView(generics.ListAPIView):
    serializer_class = ReportTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ReportTemplate.objects.all()


class ReportListView(generics.ListAPIView):
    serializer_class = GeneratedReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = GeneratedReport.objects.select_related("station", "generated_by")
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class ReportGenerateView(APIView):
    """Generate and persist a report file, returning its metadata."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request) -> Response:
        report_type = request.data.get("report_type", "station_status")
        fmt = request.data.get("format", "pdf")
        station_code = request.data.get("station")
        station = (
            Station.objects.for_user(request.user).filter(code=station_code).first()
            if station_code
            else None
        )
        title = request.data.get(
            "title", f"{report_type.replace('_', ' ').title()} ({fmt.upper()})"
        )

        ext_map = {"pdf": "pdf", "excel": "xlsx", "csv": "csv", "json": "json"}
        if fmt == "pdf":
            content = ReportGenerator.generate_pdf(
                report_type, station=station, title=title
            )
        elif fmt == "excel":
            content = ReportGenerator.generate_excel(
                report_type, station=station, title=title
            )
        elif fmt == "csv":
            content = ReportGenerator.generate_csv(report_type, station=station)
        else:
            content = ReportGenerator.generate_json(report_type, station=station)

        report = GeneratedReport(
            station=station,
            title=title,
            report_type=report_type,
            format=fmt,
            file_size=len(content),
            generated_by=request.user,
            parameters={"station": station_code},
        )
        filename = f"{report_type}_{station_code or 'all'}.{ext_map.get(fmt, 'bin')}"
        report.file.save(filename, ContentFile(content), save=True)
        return Response(
            GeneratedReportSerializer(report).data, status=status.HTTP_201_CREATED
        )


class ExportView(APIView):
    """Direct file-download export endpoint for PDF, Excel, CSV, or JSON."""

    permission_classes = [permissions.IsAuthenticated]

    def perform_content_negotiation(self, request, force=False):
        """Bypass DRF `?format=` renderer lookup since `format` selects the file type."""
        from rest_framework.renderers import JSONRenderer

        return (JSONRenderer(), JSONRenderer.media_type)

    def get(self, request) -> HttpResponse:
        report_type = request.GET.get("type", "station_status")
        fmt = request.GET.get("format", "pdf").lower()
        station_code = request.GET.get("station")
        station = (
            Station.objects.for_user(request.user).filter(code=station_code).first()
            if station_code
            else None
        )

        if fmt == "pdf":
            data = ReportGenerator.generate_pdf(report_type, station=station)
            mime, ext = "application/pdf", "pdf"
        elif fmt in ("excel", "xlsx"):
            data = ReportGenerator.generate_excel(report_type, station=station)
            mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ext = "xlsx"
        elif fmt == "csv":
            data = ReportGenerator.generate_csv(report_type, station=station)
            mime, ext = "text/csv", "csv"
        else:
            data = ReportGenerator.generate_json(report_type, station=station)
            mime, ext = "application/json", "json"

        response = HttpResponse(data, content_type=mime)
        response["Content-Disposition"] = f'attachment; filename="{report_type}.{ext}"'
        return response


class DashboardConfigView(generics.ListCreateAPIView):
    """Load or save user dashboard widgets."""

    serializer_class = DashboardWidgetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return DashboardWidget.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
