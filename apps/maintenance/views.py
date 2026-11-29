"""Maintenance API views."""

from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Asset,
    MaintenanceSchedule,
    PredictiveMaintenanceFlag,
    WorkOrder,
)
from .serializers import (
    AssetSerializer,
    MaintenanceScheduleSerializer,
    PredictiveMaintenanceFlagSerializer,
    WorkOrderSerializer,
)


class AssetListView(generics.ListCreateAPIView):
    serializer_class = AssetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Asset.objects.for_user(self.request.user).select_related(
            "station", "category"
        )
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class AssetDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AssetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Asset.objects.for_user(self.request.user)


class WorkOrderListView(generics.ListCreateAPIView):
    serializer_class = WorkOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = WorkOrder.objects.for_user(self.request.user).select_related(
            "station", "asset", "assigned_to"
        )
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        wo_status = self.request.query_params.get("status")
        if wo_status:
            qs = qs.filter(status=wo_status)
        return qs

    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)


class WorkOrderDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = WorkOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WorkOrder.objects.for_user(self.request.user)


class MaintenanceScheduleListView(generics.ListCreateAPIView):
    serializer_class = MaintenanceScheduleSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = MaintenanceSchedule.objects.select_related("asset")


class PredictiveFlagListView(generics.ListAPIView):
    serializer_class = PredictiveMaintenanceFlagSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return PredictiveMaintenanceFlag.objects.select_related(
            "asset", "asset__station"
        )


class PredictiveFlagAddressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk: int) -> Response:
        try:
            flag = PredictiveMaintenanceFlag.objects.get(pk=pk)
        except PredictiveMaintenanceFlag.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        flag.is_addressed = True
        flag.save(update_fields=["is_addressed"])
        WorkOrder.objects.create(
            station=flag.asset.station,
            asset=flag.asset,
            title=f"Predictive PM: {flag.asset.name} ({flag.get_flag_type_display()})",
            description=f"{flag.details}\n\nRecommended: {flag.recommended_action}",
            work_type=WorkOrder.WorkType.PREVENTIVE,
            priority=WorkOrder.Priority.HIGH,
            requested_by=request.user,
            scheduled_date=timezone.now(),
        )
        return Response(PredictiveMaintenanceFlagSerializer(flag).data)
