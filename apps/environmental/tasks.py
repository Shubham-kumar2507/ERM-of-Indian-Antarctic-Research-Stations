"""Environmental compliance Celery tasks."""

from __future__ import annotations

from celery import shared_task
from django.db.models import Count, Sum
from django.utils import timezone


@shared_task(name="apps.environmental.tasks.generate_compliance_report")
def generate_compliance_report() -> str:
    """Auto-generate monthly environmental compliance summary per active station."""
    from apps.stations.models import Station

    from .models import ComplianceReport, EnvironmentalImpactLog, WasteRecord

    end_date = timezone.now().date()
    start_date = end_date.replace(day=1)
    created = 0
    for station in Station.objects.filter(is_active=True):
        waste_rows = list(
            WasteRecord.objects.filter(
                station=station, generated_date__date__range=(start_date, end_date)
            )
            .values("waste_type")
            .annotate(total=Sum("quantity"), count=Count("id"))
        )
        for row in waste_rows:
            row["total"] = float(row["total"] or 0)
        incidents = EnvironmentalImpactLog.objects.filter(
            station=station, date_occurred__date__range=(start_date, end_date)
        ).count()
        ComplianceReport.objects.get_or_create(
            station=station,
            period_start=start_date,
            period_end=end_date,
            report_type=ComplianceReport.ReportType.AUDIT,
            defaults={
                "title": f"{station.name} Monthly Environmental Audit ({end_date:%Y-%m})",
                "content": {
                    "waste": waste_rows,
                    "incidents": incidents,
                    "protocol": "Madrid Protocol Annex III & V",
                },
            },
        )
        created += 1
    return f"Generated/verified {created} compliance reports"
