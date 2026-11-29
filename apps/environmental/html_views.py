"""Server-rendered HTML views for Antarctic Treaty environmental compliance."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import (
    ComplianceReport,
    EnvironmentalImpactLog,
    ProtectedAreaMonitoring,
    WasteRecord,
)


class WasteLogView(LoginRequiredMixin, TemplateView):
    """Waste tracking and environmental impact incident log."""

    template_name = "environmental/waste_log.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        ctx.update(
            {
                "stations": stations,
                "waste_records": WasteRecord.objects.filter(
                    station__in=stations
                ).select_related("station")[:30],
                "impact_logs": EnvironmentalImpactLog.objects.filter(
                    station__in=stations
                ).select_related("station", "reported_by")[:15],
                "waste_types": WasteRecord.WasteType.choices,
                "disposal_methods": WasteRecord.DisposalMethod.choices,
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        station = get_object_or_404(
            Station, pk=request.POST.get("station_id"), pk__in=station_ids
        )
        if action == "log_waste":
            WasteRecord.objects.create(
                station=station,
                waste_type=request.POST.get(
                    "waste_type", WasteRecord.WasteType.GENERAL
                ),
                quantity=request.POST.get("quantity") or 1,
                unit=request.POST.get("unit", WasteRecord.Unit.KG),
                disposal_method=request.POST.get(
                    "disposal_method", WasteRecord.DisposalMethod.STORAGE
                ),
                generated_date=timezone.now(),
                generated_by=request.user,
                storage_location=request.POST.get(
                    "storage_location", "Retrograde Yard"
                ),
                notes=request.POST.get("notes", ""),
            )
            messages.success(
                request, "Logged waste record under Madrid Protocol Annex III."
            )
        elif action == "log_impact":
            EnvironmentalImpactLog.objects.create(
                station=station,
                event_type=request.POST.get(
                    "event_type", EnvironmentalImpactLog.EventType.OTHER
                ),
                severity=request.POST.get(
                    "severity", EnvironmentalImpactLog.Severity.MINOR
                ),
                date_occurred=timezone.now(),
                location_description=request.POST.get(
                    "location_description", "Station Sector"
                ),
                description=request.POST.get("description", ""),
                immediate_action=request.POST.get("immediate_action", ""),
                reported_by=request.user,
            )
            messages.warning(request, "Environmental impact event logged.")
        return redirect("environmental:waste")


class ComplianceDashboardView(LoginRequiredMixin, TemplateView):
    """Madrid Protocol compliance reports and ASPA/ASMA monitoring."""

    template_name = "environmental/compliance.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        ctx.update(
            {
                "stations": stations,
                "compliance_reports": ComplianceReport.objects.filter(
                    station__in=stations
                ).select_related("station", "generated_by"),
                "protected_areas": ProtectedAreaMonitoring.objects.filter(
                    station__in=stations
                ).select_related("station", "observer"),
            }
        )
        return ctx

    def post(self, request):
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        station = get_object_or_404(
            Station, pk=request.POST.get("station_id"), pk__in=station_ids
        )
        end_date = timezone.now().date()
        start_date = end_date.replace(day=1)
        waste_total = (
            WasteRecord.objects.filter(
                station=station, generated_date__date__range=(start_date, end_date)
            ).aggregate(total=Sum("quantity"))["total"]
            or 0
        )
        incidents = EnvironmentalImpactLog.objects.filter(
            station=station, date_occurred__date__range=(start_date, end_date)
        ).count()
        ComplianceReport.objects.create(
            station=station,
            report_type=ComplianceReport.ReportType.AUDIT,
            title=f"{station.name} Treaty Compliance Report ({end_date:%Y-%m-%d})",
            period_start=start_date,
            period_end=end_date,
            generated_by=request.user,
            content={
                "total_waste_logged": float(waste_total),
                "incident_count": incidents,
                "compliance_score": max(70, 100 - incidents * 5),
                "protocol": "Antarctic Treaty Environmental Protocol (Annex III & V)",
            },
            status=ComplianceReport.Status.REVIEW,
        )
        messages.success(
            request, f"Auto-generated compliance report for {station.name}."
        )
        return redirect("environmental:compliance")
