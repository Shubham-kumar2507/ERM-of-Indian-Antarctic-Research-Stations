"""Safety Celery tasks."""

from celery import shared_task
from django.utils import timezone


@shared_task(name="apps.safety.tasks.check_overdue_parties")
def check_overdue_parties():
    from apps.telemetry.models import Alert

    from .models import FieldParty

    now = timezone.now()
    overdue = FieldParty.objects.filter(status="deployed", expected_return__lt=now)
    for party in overdue:
        party.status = "overdue"
        party.save(update_fields=["status"])
        Alert.objects.create(
            station=party.station,
            severity="critical",
            title=f"Field party overdue: {party.name}",
            message=f"Expected return was {party.expected_return}. Current status unknown.",
        )
    return f"Checked field parties: {overdue.count()} overdue"
