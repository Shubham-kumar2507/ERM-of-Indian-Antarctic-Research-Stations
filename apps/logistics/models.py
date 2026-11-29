"""Logistics models — expeditions, cargo, shipments, and supply forecasting."""

from __future__ import annotations

from django.db import models


class Expedition(models.Model):
    class Status(models.TextChoices):
        PLANNING = "planning", "Planning"
        LOADING = "loading", "Loading"
        IN_TRANSIT = "in_transit", "In Transit"
        ARRIVED = "arrived", "Arrived"
        COMPLETED = "completed", "Completed"

    class Transport(models.TextChoices):
        SHIP = "ship", "Ship"
        AIRCRAFT = "aircraft", "Aircraft"
        HELICOPTER = "helicopter", "Helicopter"

    name = models.CharField(max_length=200)
    expedition_number = models.CharField(max_length=32, unique=True)
    season = models.CharField(max_length=16, blank=True, default="")
    departure_date = models.DateTimeField(null=True, blank=True)
    arrival_date = models.DateTimeField(null=True, blank=True)
    return_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PLANNING
    )
    transport_type = models.CharField(max_length=12, choices=Transport.choices)
    vessel_name = models.CharField(max_length=100, blank=True, default="")
    origin = models.CharField(max_length=100, default="Goa, India")
    destination = models.CharField(max_length=100, default="")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-departure_date"]

    def __str__(self) -> str:
        return f"{self.expedition_number}: {self.name}"


class CargoManifest(models.Model):
    class Priority(models.TextChoices):
        ROUTINE = "routine", "Routine"
        URGENT = "urgent", "Urgent"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        LOADED = "loaded", "Loaded"
        IN_TRANSIT = "in_transit", "In Transit"
        DELIVERED = "delivered", "Delivered"

    expedition = models.ForeignKey(
        Expedition, on_delete=models.CASCADE, related_name="cargo"
    )
    item = models.ForeignKey(
        "inventory.InventoryItem", on_delete=models.SET_NULL, null=True, blank=True
    )
    description = models.CharField(max_length=300)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=1)
    weight_kg = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    volume_cbm = models.DecimalField(
        max_digits=10, decimal_places=3, null=True, blank=True
    )
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.ROUTINE
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PLANNED
    )
    tracking_number = models.CharField(max_length=64, blank=True, default="")
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-priority", "description"]

    def __str__(self) -> str:
        return f"{self.description} ({self.expedition.expedition_number})"


class ShipmentSchedule(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        DELAYED = "delayed", "Delayed"
        IN_TRANSIT = "in_transit", "In Transit"
        ARRIVED = "arrived", "Arrived"
        CANCELLED = "cancelled", "Cancelled"

    name = models.CharField(max_length=200)
    transport_type = models.CharField(
        max_length=12, choices=Expedition.Transport.choices
    )
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    scheduled_departure = models.DateTimeField()
    scheduled_arrival = models.DateTimeField()
    actual_departure = models.DateTimeField(null=True, blank=True)
    actual_arrival = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.SCHEDULED
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["scheduled_departure"]

    def __str__(self) -> str:
        return f"{self.name} ({self.status})"


class SupplyForecast(models.Model):
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="supply_forecasts"
    )
    item_category = models.ForeignKey(
        "inventory.ItemCategory", on_delete=models.CASCADE
    )
    current_stock = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    daily_consumption_rate = models.DecimalField(
        max_digits=10, decimal_places=4, default=0
    )
    days_remaining = models.IntegerField(default=0)
    forecast_date = models.DateField()
    reorder_needed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["days_remaining"]

    def __str__(self) -> str:
        return f"{self.station.code} {self.item_category.name}: {self.days_remaining}d"
