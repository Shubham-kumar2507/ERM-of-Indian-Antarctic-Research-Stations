"""Logistics Celery tasks."""

from celery import shared_task
from django.utils import timezone


@shared_task(name="apps.logistics.tasks.calculate_supply_forecasts")
def calculate_supply_forecasts():
    from django.db.models import Sum

    from apps.inventory.models import InventoryItem, ItemCategory
    from apps.stations.models import Station

    from .models import SupplyForecast

    today = timezone.now().date()
    for station in Station.objects.filter(is_active=True):
        for cat in ItemCategory.objects.all():
            items = InventoryItem.objects.filter(station=station, category=cat)
            total = items.aggregate(total=Sum("current_quantity"))["total"] or 0
            # Estimate daily consumption from recent movements
            from datetime import timedelta

            from apps.inventory.models import StockMovement

            week_ago = timezone.now() - timedelta(days=7)
            used = (
                StockMovement.objects.filter(
                    item__station=station,
                    item__category=cat,
                    movement_type="out",
                    timestamp__gte=week_ago,
                ).aggregate(total=Sum("quantity"))["total"]
                or 0
            )
            daily_rate = float(used) / 7 if used else 0
            days = int(float(total) / daily_rate) if daily_rate > 0 else 999
            SupplyForecast.objects.update_or_create(
                station=station,
                item_category=cat,
                forecast_date=today,
                defaults={
                    "current_stock": total,
                    "daily_consumption_rate": daily_rate,
                    "days_remaining": days,
                    "reorder_needed": days < 30,
                },
            )
    return "Supply forecast calculated"
