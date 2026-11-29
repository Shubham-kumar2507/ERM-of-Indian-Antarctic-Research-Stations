"""Server-rendered HTML views for equipment asset registry and maintenance work orders."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import (
    Asset,
    MaintenanceSchedule,
    PredictiveMaintenanceFlag,
    WorkOrder,
)


class AssetsRegistryView(LoginRequiredMixin, TemplateView):
    """Asset registry with status indicators and AI predictive maintenance flags."""

    template_name = "maintenance/assets.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        assets = Asset.objects.filter(station__in=stations).select_related(
            "station", "category"
        )
        flags = PredictiveMaintenanceFlag.objects.filter(
            asset__station__in=stations, is_addressed=False
        ).select_related("asset", "asset__station", "sensor")
        ctx.update(
            {
                "stations": stations,
                "assets": assets,
                "predictive_flags": flags,
                "schedules": MaintenanceSchedule.objects.filter(
                    asset__station__in=stations, is_active=True
                ).select_related("asset")[:12],
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "address_flag":
            flag = get_object_or_404(
                PredictiveMaintenanceFlag,
                pk=request.POST.get("flag_id"),
                asset__station_id__in=station_ids,
            )
            flag.is_addressed = True
            flag.save(update_fields=["is_addressed"])
            WorkOrder.objects.create(
                station=flag.asset.station,
                asset=flag.asset,
                title=f"Predictive PM: {flag.asset.name}",
                description=f"{flag.details}\n\nAction: {flag.recommended_action}",
                work_type=WorkOrder.WorkType.PREVENTIVE,
                priority=WorkOrder.Priority.HIGH,
                requested_by=request.user,
                scheduled_date=timezone.now(),
            )
            messages.success(
                request,
                f"Converted predictive flag on {flag.asset.name} into Work Order.",
            )
        return redirect("maintenance:assets")


class WorkOrderBoardView(LoginRequiredMixin, TemplateView):
    """Kanban work-order board and work-order creation."""

    template_name = "maintenance/work_orders.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        wos = WorkOrder.objects.filter(station__in=stations).select_related(
            "station", "asset", "assigned_to"
        )
        ctx.update(
            {
                "assets": Asset.objects.filter(station__in=stations),
                "open_orders": wos.filter(status__in=["open", "assigned"]),
                "in_progress_orders": wos.filter(status__in=["in_progress", "on_hold"]),
                "completed_orders": wos.filter(status="completed")[:12],
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "create_wo":
            asset = get_object_or_404(
                Asset, pk=request.POST.get("asset_id"), station_id__in=station_ids
            )
            WorkOrder.objects.create(
                station=asset.station,
                asset=asset,
                title=request.POST.get("title", "Maintenance Task"),
                description=request.POST.get("description", ""),
                work_type=request.POST.get("work_type", WorkOrder.WorkType.CORRECTIVE),
                priority=request.POST.get("priority", WorkOrder.Priority.MEDIUM),
                requested_by=request.user,
                scheduled_date=timezone.now(),
            )
            messages.success(request, f"Created work order for {asset.name}.")
        elif action == "advance_wo":
            wo = get_object_or_404(
                WorkOrder, pk=request.POST.get("wo_id"), station_id__in=station_ids
            )
            next_status = request.POST.get("next_status", WorkOrder.Status.COMPLETED)
            wo.status = next_status
            if next_status == WorkOrder.Status.COMPLETED:
                wo.completed_date = timezone.now()
            wo.save()
            messages.success(
                request, f"Work order #{wo.pk} moved to {wo.get_status_display()}."
            )
        return redirect("maintenance:work_orders")
