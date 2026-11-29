"""Reports admin configuration."""

from django.contrib import admin

from .models import (
    DashboardWidget,
    GeneratedReport,
    ReportTemplate,
    ScheduledReport,
)


@admin.register(ReportTemplate)
class ReportTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "report_type", "is_system", "created_at")
    list_filter = ("report_type", "is_system")


@admin.register(GeneratedReport)
class GeneratedReportAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "station",
        "report_type",
        "format",
        "file_size",
        "generated_at",
    )
    list_filter = ("format", "report_type", "station")


@admin.register(ScheduledReport)
class ScheduledReportAdmin(admin.ModelAdmin):
    list_display = ("template", "station", "frequency", "is_active", "next_generation")
    list_filter = ("frequency", "is_active")


@admin.register(DashboardWidget)
class DashboardWidgetAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "station", "widget_type", "is_visible")
    list_filter = ("widget_type", "is_visible")
