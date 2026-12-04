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
                "disciplines": ResearchProject.Discipline.choices,
                "sample_types": SampleLog.SampleType.choices,
                "bookings": InstrumentBooking.objects.filter(
                    station__in=stations
                ).select_related("station", "project", "booked_by")[:12],
                "samples": SampleLog.objects.filter(
                    station__in=stations
                ).select_related("project", "station")[:15],
                "datasets": Dataset.objects.filter(project__in=projects).select_related(
                    "project", "uploaded_by"
                )[:12],
                "publications": Publication.objects.filter(
                    project__station__in=stations
                )[:10],
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "create_project":
            title = request.POST.get("title", "").strip()
            institution = request.POST.get("institution", "").strip()
            discipline = request.POST.get("discipline", "")
            valid_disciplines = {
                choice[0] for choice in ResearchProject.Discipline.choices
            }
            if not title or not institution or discipline not in valid_disciplines:
                messages.error(
                    request,
                    "Enter a project title and institution, and choose a valid discipline.",
                )
                return redirect("research:projects")

            station = get_object_or_404(
                Station.objects.for_user(request.user).filter(is_active=True),
                pk=request.POST.get("station_id"),
            )
            project = ResearchProject.objects.create(
                station=station,
                title=title,
                description=request.POST.get("description", "").strip()
                or "Research project created from the station research portal.",
                principal_investigator=request.user,
                institution=institution,
                discipline=discipline,
                status=ResearchProject.Status.PROPOSED,
                start_date=timezone.localdate(),
                objectives=request.POST.get("objectives", "").strip()
                or "Define project objectives and methods with the assigned research team.",
            )
            messages.success(
                request,
                f"Project “{project.title}” created. You can now log samples against it.",
            )
        elif action == "log_sample":
            project = get_object_or_404(
                ResearchProject,
                pk=request.POST.get("project_id"),
                station_id__in=station_ids,
            )
            sample_id = request.POST.get("sample_id", "").strip()
            sample_type = request.POST.get("sample_type", "")
            collection_location = request.POST.get("collection_location", "").strip()
            description = request.POST.get("description", "").strip()
            valid_sample_types = {choice[0] for choice in SampleLog.SampleType.choices}
            if (
                not sample_id
                or not collection_location
                or not description
                or sample_type not in valid_sample_types
            ):
                messages.error(
                    request,
                    "Complete the sample ID, type, collection location, and notes.",
                )
                return redirect("research:projects")
            if SampleLog.objects.filter(sample_id=sample_id).exists():
                messages.error(request, f"Sample ID “{sample_id}” is already in use.")
                return redirect("research:projects")

            SampleLog.objects.create(
                project=project,
                station=project.station,
                sample_id=sample_id,
                sample_type=sample_type,
                collection_date=timezone.now(),
                collection_location=collection_location,
                collector=request.user,
                description=description,
                storage_conditions=request.POST.get("storage_conditions", "").strip(),
                quantity=request.POST.get("quantity", "").strip(),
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
