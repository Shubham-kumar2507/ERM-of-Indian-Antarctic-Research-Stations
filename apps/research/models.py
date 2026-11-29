"""Research project management models."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.stations.models import StationScopedQuerySet


class ResearchProject(models.Model):
    """An approved or proposed Antarctic research project."""

    class Discipline(models.TextChoices):
        GEOLOGY = "geology", "Geology"
        GLACIOLOGY = "glaciology", "Glaciology"
        METEOROLOGY = "meteorology", "Meteorology"
        BIOLOGY = "biology", "Biology"
        OCEANOGRAPHY = "oceanography", "Oceanography"
        ATMOSPHERIC = "atmospheric", "Atmospheric Science"
        SPACE_PHYSICS = "space_physics", "Space Physics"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        PROPOSED = "proposed", "Proposed"
        APPROVED = "approved", "Approved"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        SUSPENDED = "suspended", "Suspended"

    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.CASCADE,
        related_name="research_projects",
    )
    title = models.CharField(max_length=250)
    description = models.TextField()
    principal_investigator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pi_projects",
    )
    co_investigators = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="coi_projects",
        blank=True,
    )
    institution = models.CharField(max_length=200)
    discipline = models.CharField(max_length=24, choices=Discipline.choices)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PROPOSED
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    permit_number = models.CharField(max_length=64, blank=True, default="")
    permit_valid_until = models.DateField(null=True, blank=True)
    funding_source = models.CharField(max_length=200, blank=True, default="")
    budget_amount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    objectives = models.TextField()
    methodology = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-start_date", "title"]

    def __str__(self) -> str:
        return f"{self.title} ({self.station.code})"


class InstrumentBooking(models.Model):
    """Scheduled reservation of scientific laboratory or field instruments."""

    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.CASCADE,
        related_name="instrument_bookings",
    )
    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
    )
    instrument_name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    booked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="instrument_bookings",
    )
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    purpose = models.TextField()
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.REQUESTED
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_bookings",
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-start_datetime"]

    def __str__(self) -> str:
        return f"{self.instrument_name} ({self.start_datetime:%Y-%m-%d})"


class SampleLog(models.Model):
    """Physical field or lab sample metadata and chain-of-custody."""

    class SampleType(models.TextChoices):
        ROCK = "rock", "Rock"
        ICE_CORE = "ice_core", "Ice Core"
        WATER = "water", "Water"
        SOIL = "soil", "Soil"
        BIOLOGICAL = "biological", "Biological"
        ATMOSPHERIC = "atmospheric", "Atmospheric"
        OTHER = "other", "Other"

    class AnalysisStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        SHIPPED = "shipped", "Shipped to Mainland"

    project = models.ForeignKey(
        ResearchProject, on_delete=models.CASCADE, related_name="samples"
    )
    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="samples"
    )
    sample_id = models.CharField(max_length=64, unique=True)
    sample_type = models.CharField(max_length=16, choices=SampleType.choices)
    collection_date = models.DateTimeField()
    collection_location = models.CharField(max_length=200)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    collector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="collected_samples",
    )
    description = models.TextField()
    storage_conditions = models.CharField(max_length=200, blank=True, default="")
    quantity = models.CharField(max_length=64, blank=True, default="")
    analysis_status = models.CharField(
        max_length=16,
        choices=AnalysisStatus.choices,
        default=AnalysisStatus.PENDING,
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = StationScopedQuerySet.as_manager()

    class Meta:
        ordering = ["-collection_date"]

    def __str__(self) -> str:
        return f"{self.sample_id} ({self.get_sample_type_display()})"


class Dataset(models.Model):
    """Research dataset upload with scientific metadata and optional DOI."""

    class Format(models.TextChoices):
        CSV = "csv", "CSV"
        NETCDF = "netcdf", "NetCDF"
        HDF5 = "hdf5", "HDF5"
        JSON = "json", "JSON"
        OTHER = "other", "Other"

    project = models.ForeignKey(
        ResearchProject, on_delete=models.CASCADE, related_name="datasets"
    )
    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="datasets",
    )
    title = models.CharField(max_length=250)
    description = models.TextField()
    file = models.FileField(upload_to="datasets/", null=True, blank=True)
    file_size = models.IntegerField(default=0)
    format = models.CharField(max_length=12, choices=Format.choices, default=Format.CSV)
    metadata = models.JSONField(default=dict, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="uploaded_datasets",
    )
    is_public = models.BooleanField(default=False)
    doi = models.CharField(max_length=128, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class Publication(models.Model):
    """Research output and publication tracking."""

    class PubType(models.TextChoices):
        JOURNAL = "journal", "Journal Article"
        CONFERENCE = "conference", "Conference Paper"
        THESIS = "thesis", "Thesis"
        REPORT = "report", "Technical Report"
        DATASET = "dataset", "Data Paper"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under Review"
        ACCEPTED = "accepted", "Accepted"
        PUBLISHED = "published", "Published"

    project = models.ForeignKey(
        ResearchProject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publications",
    )
    title = models.CharField(max_length=300)
    authors = models.JSONField(default=list, blank=True)
    journal = models.CharField(max_length=200, blank=True, default="")
    conference = models.CharField(max_length=200, blank=True, default="")
    publication_date = models.DateField(null=True, blank=True)
    doi = models.CharField(max_length=128, blank=True, default="")
    abstract = models.TextField(blank=True, default="")
    url = models.URLField(blank=True, default="")
    publication_type = models.CharField(
        max_length=16, choices=PubType.choices, default=PubType.JOURNAL
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-publication_date", "-created_at"]

    def __str__(self) -> str:
        return self.title
