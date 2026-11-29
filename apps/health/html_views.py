"""Server-rendered HTML views for telemedicine, confidential records, and evacuations."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from apps.accounts.models import Role
from apps.accounts.permissions import user_has_role
from apps.personnel.models import ExpeditionMember
from apps.stations.models import Station

from .models import (
    MedicalEvacuation,
    MedicalRecord,
    MedicineStock,
    TeleConsultation,
)


class TeleConsultationDashboardView(LoginRequiredMixin, TemplateView):
    """Telemedicine requests, confidential medical records, and medicine stock."""

    template_name = "health/teleconsultation.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not user_has_role(
            request.user, *Role.values
        ):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        can_view_confidential = user_has_role(
            self.request.user, Role.DOCTOR, Role.STATION_LEADER, Role.HQ_ADMIN
        )

        ctx["stations"] = stations
        ctx["can_view_confidential"] = can_view_confidential
        ctx["medicines"] = MedicineStock.objects.filter(
            station__in=stations
        ).select_related("station")

        if can_view_confidential:
            ctx["consultations"] = TeleConsultation.objects.filter(
                station__in=stations
            ).select_related("patient__user", "station")
            ctx["evacuations"] = MedicalEvacuation.objects.filter(
                station__in=stations
            ).select_related("patient__user", "station")
            ctx["medical_records"] = MedicalRecord.objects.filter(
                member__station__in=stations
            ).select_related("member__user", "member__station")
            ctx["patients"] = ExpeditionMember.objects.filter(
                station__in=stations
            ).select_related("user", "station")
        else:
            ctx["consultations"] = []
            ctx["evacuations"] = []
            ctx["medical_records"] = []
            ctx["patients"] = []
        return ctx

    def post(self, request):
        if not user_has_role(
            request.user, Role.DOCTOR, Role.STATION_LEADER, Role.HQ_ADMIN
        ):
            raise PermissionDenied

        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "request_consult":
            patient = get_object_or_404(
                ExpeditionMember,
                pk=request.POST.get("patient_id"),
                station_id__in=station_ids,
            )
            TeleConsultation.objects.create(
                patient=patient,
                station=patient.station,
                requesting_doctor=request.user,
                chief_complaint=request.POST.get("chief_complaint", ""),
                priority=request.POST.get(
                    "priority", TeleConsultation.Priority.ROUTINE
                ),
                vitals={
                    "bp": request.POST.get("bp", "120/80"),
                    "temp_c": request.POST.get("temp_c", "36.8"),
                    "spo2": request.POST.get("spo2", "98%"),
                },
                preliminary_diagnosis=request.POST.get("preliminary_diagnosis", ""),
            )
            messages.success(
                request, "Tele-consultation queued for mainland physician."
            )
        elif action == "request_evac":
            patient = get_object_or_404(
                ExpeditionMember,
                pk=request.POST.get("patient_id"),
                station_id__in=station_ids,
            )
            MedicalEvacuation.objects.create(
                patient=patient,
                station=patient.station,
                reason=request.POST.get("reason", "Medical emergency"),
                severity=request.POST.get(
                    "severity", MedicalEvacuation.Severity.URGENT
                ),
                requested_by=request.user,
                destination_hospital=request.POST.get(
                    "destination_hospital", "Cape Town / Hobart Trauma Center"
                ),
            )
            messages.warning(request, "MEDEVAC workflow initiated and flagged for HQ.")
        return redirect("health:teleconsultation")
