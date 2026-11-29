"""Server-rendered HTML views for research projects, samples, bookings, datasets, and publications."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import Dataset, InstrumentBooking, Publication, ResearchProject, SampleLog


class ResearchPortalView(LoginRequiredMixin, TemplateView):
    """Research projects, permits, instrument bookings, sample logs, datasets, publications."""

    template_name = "research/projects.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        projects = ResearchProject.objects.filter(station__in=stations).select_related(
            "station", "principal_investigator"
        )
        ctx.update(
            {
                "stations": stations,
                "projects": projects,
                "bookings": InstrumentBooking.objects.filter(
                    station__in=stations
                ).select_related("station", "project", "booked_by")[:12],
                "samples": SampleLog.objects.filter(
                    station__in=stations
                ).select_related("project", "station")[:15],
                "datasets": Dataset.objects.filter(project__in=projects).select_related(
                    "project", "uploaded_by"
                )[:12],
                "publications": Publication.objects.all()[:10],
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "log_sample":
            project = get_object_or_404(
                ResearchProject,
                pk=request.POST.get("project_id"),
                station_id__in=station_ids,
            )
            SampleLog.objects.create(
                project=project,
                station=project.station,
                sample_id=request.POST.get("sample_id"),
                sample_type=request.POST.get(
                    "sample_type", SampleLog.SampleType.ICE_CORE
                ),
                collection_date=timezone.now(),
                collection_location=request.POST.get(
                    "collection_location", "Sector Alpha"
                ),
                collector=request.user,
                description=request.POST.get("description", ""),
                storage_conditions=request.POST.get(
                    "storage_conditions", "-20°C Vault"
                ),
                quantity=request.POST.get("quantity", "1 core"),
            )
            messages.success(request, "Sample recorded in expedition log.")
        elif action == "book_instrument":
            station = get_object_or_404(
                Station, pk=request.POST.get("station_id"), pk__in=station_ids
            )
            InstrumentBooking.objects.create(
                station=station,
                instrument_name=request.POST.get("instrument_name", "Spectrometer"),
                booked_by=request.user,
                start_datetime=timezone.now(),
                end_datetime=timezone.now() + timezone.timedelta(hours=4),
                purpose=request.POST.get("purpose", "Calibration & sampling"),
            )
            messages.success(request, "Instrument booking submitted.")
        return redirect("research:projects")
