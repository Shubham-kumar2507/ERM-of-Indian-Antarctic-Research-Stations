"""Server-rendered HTML views for personnel roster and duty schedules."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import DutyRoster, ExpeditionMember


class PersonnelRosterView(LoginRequiredMixin, TemplateView):
    """Expedition team roster, duty grid, and handover tracking."""

    template_name = "personnel/roster.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        members = (
            ExpeditionMember.objects.filter(station__in=stations)
            .select_related("user", "station")
            .prefetch_related("certifications")
        )
        team = self.request.GET.get("team")
        if team:
            members = members.filter(team_type=team)

        duties = DutyRoster.objects.filter(station__in=stations).select_related(
            "member__user", "station"
        )[:25]
        ctx.update(
            {
                "members": members,
                "duties": duties,
                "team_filter": team or "",
                "stations": stations,
            }
        )
        return ctx

    def post(self, request):
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        member = get_object_or_404(
            ExpeditionMember,
            pk=request.POST.get("member_id"),
            station_id__in=station_ids,
        )
        status_val = request.POST.get("handover_status")
        if status_val in ExpeditionMember.HandoverStatus.values:
            member.handover_status = status_val
            member.handover_notes = request.POST.get(
                "handover_notes", member.handover_notes
            )
            member.save(
                update_fields=["handover_status", "handover_notes", "updated_at"]
            )
            messages.success(
                request, f"Updated handover status for {member.user.username}."
            )
        return redirect("personnel:roster")
