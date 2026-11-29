"""Maintenance admin configuration."""

from django.contrib import admin

from .models import (
    Asset,
    AssetCategory,
    MaintenanceSchedule,
    PredictiveMaintenanceFlag,
    WorkOrder,
)


@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("asset_tag", "name", "station", "category", "status", "criticality")
    list_filter = ("station", "status", "criticality", "category")
    search_fields = ("asset_tag", "name", "serial_number")


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "station",
        "asset",
        "work_type",
        "priority",
        "status",
        "scheduled_date",
    )
    list_filter = ("station", "work_type", "priority", "status")
    search_fields = ("title", "asset__name")


@admin.register(MaintenanceSchedule)
class MaintenanceScheduleAdmin(admin.ModelAdmin):
    list_display = ("asset", "task_description", "frequency", "next_due", "is_active")
    list_filter = ("frequency", "is_active")


@admin.register(PredictiveMaintenanceFlag)
class PredictiveMaintenanceFlagAdmin(admin.ModelAdmin):
    list_display = ("asset", "flag_type", "confidence", "is_addressed", "created_at")
    list_filter = ("flag_type", "is_addressed")
