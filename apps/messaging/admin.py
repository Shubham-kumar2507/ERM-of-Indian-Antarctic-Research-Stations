"""Messaging admin configuration."""

from django.contrib import admin

from .models import Announcement, Message, SyncLog, TaskBoard, TaskItem


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "subject",
        "sender",
        "station",
        "priority",
        "sync_status",
        "created_at",
    )
    list_filter = ("priority", "sync_status", "station")
    search_fields = ("subject", "body")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "station",
        "priority",
        "is_pinned",
        "posted_by",
        "created_at",
    )
    list_filter = ("priority", "is_pinned", "station")


@admin.register(TaskBoard)
class TaskBoardAdmin(admin.ModelAdmin):
    list_display = ("title", "station")


@admin.register(TaskItem)
class TaskItemAdmin(admin.ModelAdmin):
    list_display = ("title", "board", "status", "priority", "assigned_to", "due_date")
    list_filter = ("status", "priority", "board")


@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = (
        "station",
        "direction",
        "data_type",
        "records_count",
        "bytes_transferred",
        "compression_ratio",
        "status",
        "started_at",
    )
    list_filter = ("direction", "status", "station")
