"""Inventory models — stock, movements, and expiry tracking."""

from __future__ import annotations

from django.conf import settings
from django.db import models


class ItemCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    icon = models.CharField(max_length=10, blank=True, default="📦")

    class Meta:
        verbose_name_plural = "item categories"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class InventoryItem(models.Model):
    """A trackable item held in station stock."""

    class Unit(models.TextChoices):
        PCS = "pcs", "Pieces"
        KG = "kg", "Kilograms"
        L = "L", "Litres"
        BOXES = "boxes", "Boxes"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="inventory_items"
    )
    category = models.ForeignKey(
        ItemCategory, on_delete=models.PROTECT, related_name="items"
    )
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=64, unique=True)
    description = models.TextField(blank=True, default="")
    unit = models.CharField(max_length=10, choices=Unit.choices, default=Unit.PCS)
    current_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    minimum_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    maximum_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expiry_date = models.DateField(null=True, blank=True)
    batch_number = models.CharField(max_length=64, blank=True, default="")
    storage_location = models.CharField(max_length=200, blank=True, default="")
    barcode = models.CharField(max_length=128, blank=True, null=True)
    qr_code = models.CharField(max_length=256, blank=True, null=True)
    is_perishable = models.BooleanField(default=False)
    is_hazardous = models.BooleanField(default=False)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.sku})"

    @property
    def is_low_stock(self) -> bool:
        return self.current_quantity <= self.minimum_quantity


class StockMovement(models.Model):
    """Record of stock in, out, transfer, or adjustment."""

    class MovementType(models.TextChoices):
        IN = "in", "Stock In"
        OUT = "out", "Stock Out"
        ADJUSTMENT = "adjustment", "Adjustment"
        TRANSFER = "transfer", "Transfer"
        DISPOSED = "disposed", "Disposed"

    item = models.ForeignKey(
        InventoryItem, on_delete=models.CASCADE, related_name="movements"
    )
    movement_type = models.CharField(max_length=12, choices=MovementType.choices)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.CharField(max_length=100, blank=True, default="")
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    notes = models.TextField(blank=True, default="")
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        return f"{self.movement_type}: {self.item.name} x{self.quantity}"


class ExpiryAlert(models.Model):
    item = models.ForeignKey(
        InventoryItem, on_delete=models.CASCADE, related_name="expiry_alerts"
    )
    alert_date = models.DateField()
    days_before_expiry = models.IntegerField()
    is_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["alert_date"]

    def __str__(self) -> str:
        return f"Expiry alert: {self.item.name} in {self.days_before_expiry}d"
