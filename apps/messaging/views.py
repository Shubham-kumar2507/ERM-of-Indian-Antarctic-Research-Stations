"""Messaging and delta-sync API views."""

import json

from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.stations.models import Station

from .models import (
    Announcement,
    Message,
    SyncLog,
    TaskBoard,
    TaskItem,
    compress_payload,
)
from .serializers import (
    AnnouncementSerializer,
    MessageSerializer,
    SyncLogSerializer,
    TaskBoardSerializer,
    TaskItemSerializer,
)


class MessageListView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Message.objects.select_related("sender", "station")
        station = self.request.query_params.get("station")
        if station:
            qs = qs.filter(Q(station__code=station) | Q(station__isnull=True))
        return qs

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)


class AnnouncementListView(generics.ListCreateAPIView):
    serializer_class = AnnouncementSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Announcement.objects.select_related("station", "posted_by")

    def perform_create(self, serializer):
        serializer.save(posted_by=self.request.user)


class TaskBoardListView(generics.ListCreateAPIView):
    serializer_class = TaskBoardSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = TaskBoard.objects.select_related("station")


class TaskItemListView(generics.ListCreateAPIView):
    serializer_class = TaskItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = TaskItem.objects.select_related("board", "assigned_to")
        board_id = self.request.query_params.get("board")
        if board_id:
            qs = qs.filter(board_id=board_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class TaskItemDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TaskItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = TaskItem.objects.all()


class SyncLogListView(generics.ListAPIView):
    serializer_class = SyncLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = SyncLog.objects.select_related("station")


class DeltaSyncTriggerView(APIView):
    """Trigger compressed delta-sync for queued store-and-forward records."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request) -> Response:
        station_code = request.data.get("station")
        station = (
            Station.objects.for_user(request.user).filter(code=station_code).first()
        )
        if not station:
            station = Station.objects.for_user(request.user).first()
        if not station:
            return Response(
                {"detail": "No accessible station."}, status=status.HTTP_400_BAD_REQUEST
            )

        queued = Message.objects.filter(
            Q(station=station) | Q(station__isnull=True),
            sync_status=Message.SyncStatus.QUEUED,
        )
        items = [
            {
                "id": m.pk,
                "hash": m.sync_hash,
                "subject": m.subject,
                "body": m.body,
                "priority": m.priority,
                "created_at": m.created_at.isoformat(),
            }
            for m in queued
        ]
        raw_json = json.dumps(items)
        compressed, ratio = compress_payload(raw_json)
        count = len(items)
        if count:
            queued.update(sync_status=Message.SyncStatus.SYNCED)
        log = SyncLog.objects.create(
            station=station,
            direction=SyncLog.Direction.UPLOAD,
            data_type="messages_delta",
            records_count=count,
            bytes_transferred=len(compressed),
            compression_ratio=ratio,
            status=SyncLog.Status.COMPLETED,
            completed_at=timezone.now(),
        )
        return Response(SyncLogSerializer(log).data)
