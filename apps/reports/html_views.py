"""Server-rendered HTML views for PDF/Excel/CSV report generation and downloads."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.files.base import ContentFile
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.views import View
from django.views.generic import TemplateView

from apps.stations.models import Station

from .generators import ReportGenerator
from .models import GeneratedReport, ReportTemplate, ReportType, ScheduledReport


class ReportArchiveView(LoginRequiredMixin, TemplateView):
    """List generated and scheduled reports."""

    template_name = "reports/list.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        ctx.update(
            {
                "reports": GeneratedReport.objects.filter(station__in=stations)
                | GeneratedReport.objects.filter(station__isnull=True),
                "scheduled": ScheduledReport.objects.select_related(
                    "template", "station"
                ),
                "templates": ReportTemplate.objects.all(),
            }
        )
        return ctx


class ReportGeneratePageView(LoginRequiredMixin, TemplateView):
    """Interactive form to generate PDF, Excel, CSV, or JSON operational reports."""

    template_name = "reports/generate.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(
            {
                "stations": Station.objects.for_user(self.request.user).filter(
                    is_active=True
                ),
                "report_types": ReportType.choices,
                "formats": GeneratedReport.Format.choices,
            }
        )
        return ctx

    def post(self, request):
        report_type = request.POST.get("report_type", ReportType.STATION_STATUS)
        fmt = request.POST.get("format", GeneratedReport.Format.PDF)
        station_code = request.POST.get("station")
        station = (
            Station.objects.for_user(request.user).filter(code=station_code).first()
            if station_code
            else None
        )
        title = (
            request.POST.get("title")
            or f"{report_type.replace('_', ' ').title()} ({fmt.upper()})"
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
        messages.success(request, f"Generated {fmt.upper()} report: {report.title}")
        return redirect("reports:list")


class ReportDownloadView(LoginRequiredMixin, View):
    """Download a persisted report file or generate inline if requested."""

    def get(self, request, pk: int):
        report = get_object_or_404(GeneratedReport, pk=pk)
        mime_map = {
            "pdf": "application/pdf",
            "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "csv": "text/csv",
            "json": "application/json",
        }
        ext_map = {"pdf": "pdf", "excel": "xlsx", "csv": "csv", "json": "json"}
        data = report.file.read() if report.file else b""
        resp = HttpResponse(
            data, content_type=mime_map.get(report.format, "application/octet-stream")
        )
        resp["Content-Disposition"] = (
            f'attachment; filename="{report.report_type}_{report.pk}.{ext_map.get(report.format, "bin")}"'
        )
        return resp
