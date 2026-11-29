"""Logistics admin."""

from django.contrib import admin

from .models import CargoManifest, Expedition, ShipmentSchedule, SupplyForecast


@admin.register(Expedition)
class ExpeditionAdmin(admin.ModelAdmin):
    list_display = (
        "expedition_number",
        "name",
        "status",
        "transport_type",
        "departure_date",
    )
    list_filter = ("status", "transport_type")
    search_fields = ("name", "expedition_number")


@admin.register(CargoManifest)
class CargoManifestAdmin(admin.ModelAdmin):
    list_display = (
        "description",
        "expedition",
        "quantity",
        "weight_kg",
        "priority",
        "status",
    )
    list_filter = ("priority", "status")


@admin.register(ShipmentSchedule)
class ShipmentScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "transport_type",
        "origin",
        "destination",
        "status",
        "scheduled_departure",
    )
    list_filter = ("status", "transport_type")


@admin.register(SupplyForecast)
class SupplyForecastAdmin(admin.ModelAdmin):
    list_display = (
        "station",
        "item_category",
        "days_remaining",
        "reorder_needed",
        "forecast_date",
    )
    list_filter = ("station", "reorder_needed")
