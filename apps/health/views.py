"""Health API views with strict medical RBAC and station scoping."""

from rest_framework import generics, permissions

from apps.accounts.permissions import IsMedicalStaff

from .models import (
    MedicalEvacuation,
    MedicalRecord,
    MedicineStock,
    TeleConsultation,
)
from .serializers import (
    MedicalEvacuationSerializer,
    MedicalRecordSerializer,
    MedicineStockSerializer,
    TeleConsultationSerializer,
)


class MedicalRecordListView(generics.ListCreateAPIView):
    """Confidential medical records restricted to medical staff and leadership."""

    serializer_class = MedicalRecordSerializer
    permission_classes = [permissions.IsAuthenticated, IsMedicalStaff]

    def get_queryset(self):
        from apps.stations.models import _user_station_ids

        qs = MedicalRecord.objects.select_related(
            "member", "member__station", "member__user"
        )
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(member__station_id__in=station_ids)
        return qs.order_by("pk")


class MedicineStockListView(generics.ListCreateAPIView):
    serializer_class = MedicineStockSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from apps.stations.models import _user_station_ids

        qs = MedicineStock.objects.select_related("station")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class TeleConsultationListView(generics.ListCreateAPIView):
    serializer_class = TeleConsultationSerializer
    permission_classes = [permissions.IsAuthenticated, IsMedicalStaff]

    def get_queryset(self):
        from apps.stations.models import _user_station_ids

        qs = TeleConsultation.objects.select_related("patient__user", "station")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class TeleConsultationDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TeleConsultationSerializer
    permission_classes = [permissions.IsAuthenticated, IsMedicalStaff]
    queryset = TeleConsultation.objects.all()


class MedicalEvacuationListView(generics.ListCreateAPIView):
    serializer_class = MedicalEvacuationSerializer
    permission_classes = [permissions.IsAuthenticated, IsMedicalStaff]

    def get_queryset(self):
        from apps.stations.models import _user_station_ids

        qs = MedicalEvacuation.objects.select_related("patient__user", "station")
        station_ids = _user_station_ids(self.request.user)
        if station_ids is not None:
            qs = qs.filter(station_id__in=station_ids)
        return qs
