"""Research API views."""

from rest_framework import generics, permissions

from .models import Dataset, InstrumentBooking, Publication, ResearchProject, SampleLog
from .serializers import (
    DatasetSerializer,
    InstrumentBookingSerializer,
    PublicationSerializer,
    ResearchProjectSerializer,
    SampleLogSerializer,
)


class ResearchProjectListView(generics.ListCreateAPIView):
    serializer_class = ResearchProjectSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = ResearchProject.objects.for_user(self.request.user).select_related(
            "station", "principal_investigator"
        )
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(station__code=station)
        return qs


class ResearchProjectDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ResearchProjectSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ResearchProject.objects.for_user(self.request.user)


class InstrumentBookingListView(generics.ListCreateAPIView):
    serializer_class = InstrumentBookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return InstrumentBooking.objects.for_user(self.request.user).select_related(
            "station", "project", "booked_by"
        )

    def perform_create(self, serializer):
        serializer.save(booked_by=self.request.user)


class SampleLogListView(generics.ListCreateAPIView):
    serializer_class = SampleLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SampleLog.objects.for_user(self.request.user).select_related(
            "station", "project"
        )

    def perform_create(self, serializer):
        serializer.save(collector=self.request.user)


class DatasetListView(generics.ListCreateAPIView):
    serializer_class = DatasetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Dataset.objects.select_related("project", "station")

    def perform_create(self, serializer):
        uploaded = self.request.FILES.get("file")
        size = uploaded.size if uploaded else 0
        serializer.save(uploaded_by=self.request.user, file_size=size)


class PublicationListView(generics.ListCreateAPIView):
    serializer_class = PublicationSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Publication.objects.select_related("project")
