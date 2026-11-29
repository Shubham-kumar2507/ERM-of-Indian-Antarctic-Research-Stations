"""Server-rendered HTML views for low-bandwidth store-and-forward comms and task boards."""

from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.stations.models import Station

from .models import (
    Announcement,
    Message,
    SyncLog,
    TaskBoard,
    TaskItem,
    compress_payload,
)


class InboxView(LoginRequiredMixin, TemplateView):
    """Low-bandwidth store-and-forward message queue, announcements, and delta-sync log."""

    template_name = "messaging/inbox.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        msgs = Message.objects.filter(
            Q(station__in=stations) | Q(station__isnull=True)
        ).select_related("sender", "station")[:30]
        announcements = Announcement.objects.filter(
            Q(station__in=stations) | Q(station__isnull=True)
        ).select_related("posted_by", "station")[:10]
        sync_logs = SyncLog.objects.filter(station__in=stations).select_related(
            "station"
        )[:12]
        queued_count = Message.objects.filter(
            Q(station__in=stations) | Q(station__isnull=True),
            sync_status=Message.SyncStatus.QUEUED,
        ).count()
        ctx.update(
            {
                "stations": stations,
                "inbox_messages": msgs,
                "announcements": announcements,
                "sync_logs": sync_logs,
                "queued_count": queued_count,
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "send_message":
            station_id = request.POST.get("station_id") or None
            station = (
                Station.objects.filter(pk=station_id, pk__in=station_ids).first()
                if station_id
                else None
            )
            msg = Message.objects.create(
                station=station,
                sender=request.user,
                subject=request.POST.get("subject", "Station Update"),
                body=request.POST.get("body", ""),
                priority=request.POST.get("priority", Message.Priority.NORMAL),
                sync_status=Message.SyncStatus.QUEUED,
            )
            messages.success(
                request,
                f"Message queued ({msg.compression_ratio}x zstd compression ratio).",
            )
        elif action == "trigger_sync":
            station = Station.objects.filter(pk__in=station_ids).first()
            if station:
                queued = Message.objects.filter(
                    Q(station=station) | Q(station__isnull=True),
                    sync_status=Message.SyncStatus.QUEUED,
                )
                payload = [
                    {
                        "id": m.pk,
                        "hash": m.sync_hash,
                        "subject": m.subject,
                        "body": m.body,
                    }
                    for m in queued
                ]
                compressed, ratio = compress_payload(json.dumps(payload))
                count = len(payload)
                if count:
                    queued.update(sync_status=Message.SyncStatus.SYNCED)
                SyncLog.objects.create(
                    station=station,
                    direction=SyncLog.Direction.UPLOAD,
                    data_type="messages_delta",
                    records_count=count,
                    bytes_transferred=len(compressed),
                    compression_ratio=ratio,
                    status=SyncLog.Status.COMPLETED,
                    completed_at=timezone.now(),
                )
                messages.success(
                    request,
                    f"Delta sync complete: {count} msg(s) -> {len(compressed)} bytes ({ratio}x).",
                )
        return redirect("messaging:inbox")


class TaskBoardView(LoginRequiredMixin, TemplateView):
    """Shared Kanban task board synced over low-bandwidth delta channel."""

    template_name = "messaging/task_board.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        stations = list(
            Station.objects.for_user(self.request.user).filter(is_active=True)
        )
        boards = TaskBoard.objects.filter(station__in=stations).select_related(
            "station"
        )
        board = boards.first()
        tasks = (
            board.tasks.select_related("assigned_to")
            if board
            else TaskItem.objects.none()
        )
        ctx.update(
            {
                "boards": boards,
                "active_board": board,
                "todo_tasks": tasks.filter(status="todo"),
                "in_progress_tasks": tasks.filter(status="in_progress"),
                "review_tasks": tasks.filter(status="review"),
                "done_tasks": tasks.filter(status="done"),
            }
        )
        return ctx

    def post(self, request):
        action = request.POST.get("action")
        station_ids = list(
            Station.objects.for_user(request.user).values_list("pk", flat=True)
        )
        if action == "create_task":
            board = get_object_or_404(
                TaskBoard, pk=request.POST.get("board_id"), station_id__in=station_ids
            )
            TaskItem.objects.create(
                board=board,
                title=request.POST.get("title", "New Task"),
                description=request.POST.get("description", ""),
                priority=request.POST.get("priority", TaskItem.Priority.MEDIUM),
                created_by=request.user,
            )
            messages.success(request, "Task added to shared board.")
        elif action == "move_task":
            task = get_object_or_404(
                TaskItem,
                pk=request.POST.get("task_id"),
                board__station_id__in=station_ids,
            )
            task.status = request.POST.get("status", TaskItem.Status.DONE)
            if task.status == TaskItem.Status.DONE:
                task.completed_at = timezone.now()
            task.save()
        return redirect("messaging:task_board")
