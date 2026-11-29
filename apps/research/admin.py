"""Research admin configuration."""

from django.contrib import admin

from .models import Dataset, InstrumentBooking, Publication, ResearchProject, SampleLog


@admin.register(ResearchProject)
class ResearchProjectAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "station",
        "discipline",
        "principal_investigator",
        "status",
        "permit_number",
    )
    list_filter = ("station", "discipline", "status")
    search_fields = ("title", "institution", "permit_number")


@admin.register(InstrumentBooking)
class InstrumentBookingAdmin(admin.ModelAdmin):
    list_display = (
        "instrument_name",
        "station",
        "booked_by",
        "start_datetime",
        "end_datetime",
        "status",
    )
    list_filter = ("station", "status")


@admin.register(SampleLog)
class SampleLogAdmin(admin.ModelAdmin):
    list_display = (
        "sample_id",
        "project",
        "station",
        "sample_type",
        "analysis_status",
        "collection_date",
    )
    list_filter = ("station", "sample_type", "analysis_status")
    search_fields = ("sample_id", "collection_location")


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "format", "is_public", "doi", "created_at")
    list_filter = ("format", "is_public")
    search_fields = ("title", "doi")


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "publication_type",
        "status",
        "journal",
        "publication_date",
    )
    list_filter = ("publication_type", "status")
    search_fields = ("title", "doi", "journal")
