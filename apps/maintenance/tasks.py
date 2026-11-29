"""Maintenance Celery tasks."""

from __future__ import annotations

from datetime import timedelta

from celery import shared_task
from django.utils import timezone


@shared_task(name="apps.maintenance.tasks.generate_work_orders_from_schedule")
def generate_work_orders_from_schedule() -> str:
    """Create work orders for due preventive maintenance schedules."""
    from .models import MaintenanceSchedule, WorkOrder

    now = timezone.now()
    created = 0
    freq_days = {
        "daily": 1,
        "weekly": 7,
        "monthly": 30,
        "quarterly": 90,
        "annually": 365,
    }
    due = MaintenanceSchedule.objects.filter(
        is_active=True, next_due__lte=now
    ).select_related("asset", "asset__station")
    for sched in due:
        WorkOrder.objects.create(
            station=sched.asset.station,
            asset=sched.asset,
            title=f"Scheduled {sched.frequency} maintenance: {sched.asset.name}",
            description=sched.task_description,
            work_type=WorkOrder.WorkType.PREVENTIVE,
            priority=WorkOrder.Priority.MEDIUM,
            assigned_to=sched.assigned_to,
            scheduled_date=sched.next_due,
        )
        sched.last_performed = now
        sched.next_due = now + timedelta(days=freq_days.get(sched.frequency, 30))
        sched.save(update_fields=["last_performed", "next_due"])
        created += 1
    return f"Generated {created} preventive work orders"


@shared_task(name="apps.maintenance.tasks.check_warranty_expiry")
def check_warranty_expiry() -> str:
    """Flag assets whose warranties expire within 30 days."""
    from apps.telemetry.models import Alert

    from .models import Asset

    cutoff = timezone.now().date() + timedelta(days=30)
    today = timezone.now().date()
    expiring = Asset.objects.filter(
        warranty_expiry__gte=today, warranty_expiry__lte=cutoff
    ).select_related("station")
    for asset in expiring:
        Alert.objects.get_or_create(
            station=asset.station,
            title=f"Warranty expiring: {asset.name}",
            defaults={
                "severity": "info",
                "message": f"Asset {asset.asset_tag} warranty expires {asset.warranty_expiry}.",
            },
        )
    return f"Checked warranties: {expiring.count()} expiring"


@shared_task(name="apps.maintenance.tasks.flag_overdue_maintenance")
def flag_overdue_maintenance() -> str:
    """Raise alerts for overdue open work orders."""
    from apps.telemetry.models import Alert

    from .models import WorkOrder

    now = timezone.now()
    overdue = WorkOrder.objects.filter(
        scheduled_date__lt=now,
        status__in=[WorkOrder.Status.OPEN, WorkOrder.Status.ASSIGNED],
    ).select_related("station", "asset")
    for wo in overdue:
        Alert.objects.get_or_create(
            station=wo.station,
            title=f"Overdue work order: {wo.title}",
            defaults={
                "severity": "warning",
                "message": f"Asset {wo.asset.asset_tag} scheduled for {wo.scheduled_date:%Y-%m-%d}.",
            },
        )
    return f"Found {overdue.count()} overdue work orders"
