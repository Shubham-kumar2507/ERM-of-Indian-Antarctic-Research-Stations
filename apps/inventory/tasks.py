"""Inventory Celery tasks."""

import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(name="apps.inventory.tasks.check_expiring_items")
def check_expiring_items():
    from .models import ExpiryAlert, InventoryItem

    today = timezone.now().date()
    for days in [30, 14, 7, 3, 1]:
        cutoff = today + timedelta(days=days)
        items = InventoryItem.objects.filter(expiry_date=cutoff, is_perishable=True)
        for item in items:
            ExpiryAlert.objects.get_or_create(
                item=item, days_before_expiry=days, defaults={"alert_date": today}
            )
    return "Expiry check complete"


@shared_task(name="apps.inventory.tasks.generate_reorder_alerts")
def generate_reorder_alerts():
    from django.db.models import F

    from .models import InventoryItem

    low = InventoryItem.objects.filter(current_quantity__lte=F("minimum_quantity"))
    return f"Found {low.count()} items below reorder level"
