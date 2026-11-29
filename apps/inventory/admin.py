"""Inventory admin."""

from django.contrib import admin

from .models import ExpiryAlert, InventoryItem, ItemCategory, StockMovement


@admin.register(ItemCategory)
class ItemCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon")


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "sku",
        "station",
        "category",
        "current_quantity",
        "unit",
        "expiry_date",
        "is_perishable",
    )
    list_filter = ("station", "category", "is_perishable", "is_hazardous")
    search_fields = ("name", "sku", "barcode")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("item", "movement_type", "quantity", "performed_by", "timestamp")
    list_filter = ("movement_type",)


@admin.register(ExpiryAlert)
class ExpiryAlertAdmin(admin.ModelAdmin):
    list_display = ("item", "alert_date", "days_before_expiry", "is_sent")
