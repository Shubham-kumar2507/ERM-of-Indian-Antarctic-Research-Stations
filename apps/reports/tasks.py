"""Reports Celery tasks."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.core.files.base import ContentFile
from django.utils import timezone


@shared_task(name="apps.reports.tasks.generate_scheduled_reports")
def generate_scheduled_reports() -> str:
    """Run any active ScheduledReport entries that are due."""
    from .generators import ReportGenerator
    from .models import GeneratedReport, ScheduledReport

    now = timezone.now()
    delta_map = {"daily": 1, "weekly": 7, "monthly": 30, "quarterly": 90}
    due = ScheduledReport.objects.filter(
        is_active=True, next_generation__lte=now
    ).select_related("template", "station")
    created = 0
    for sched in due:
        pdf_bytes = ReportGenerator.generate_pdf(
            sched.template.report_type,
            station=sched.station,
            title=sched.template.name,
        )
        rep = GeneratedReport(
            template=sched.template,
            station=sched.station,
            title=f"{sched.template.name} ({now:%Y-%m-%d})",
            report_type=sched.template.report_type,
            format=GeneratedReport.Format.PDF,
            file_size=len(pdf_bytes),
            generated_by=sched.created_by,
        )
        rep.file.save(
            f"scheduled_{sched.pk}_{now:%Y%m%d}.pdf", ContentFile(pdf_bytes), save=True
        )
        sched.last_generated = now
        sched.next_generation = now + timedelta(days=delta_map.get(sched.frequency, 7))
        sched.save(update_fields=["last_generated", "next_generation"])
        created += 1
    return f"Generated {created} scheduled report(s)"


@shared_task(name="apps.reports.tasks.cleanup_old_reports")
def cleanup_old_reports() -> str:
    """Remove generated reports older than 365 days."""
    from .models import GeneratedReport

    cutoff = timezone.now() - timedelta(days=365)
    old = GeneratedReport.objects.filter(generated_at__lt=cutoff)
    count = old.count()
    old.delete()
    return f"Cleaned up {count} archived report(s)"
