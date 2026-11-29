"""Low-bandwidth communication models with compression and delta-sync metadata."""

from __future__ import annotations

import hashlib
import zlib

from django.conf import settings
from django.db import models

try:
    import zstandard as zstd

    HAS_ZSTD = True
except ImportError:  # pragma: no cover - fallback when zstandard wheel not installed
    zstd = None
    HAS_ZSTD = False


def compress_payload(text: str) -> tuple[bytes, float]:
    """Compress UTF-8 payload using zstd (or zlib fallback) and return (bytes, ratio)."""
    raw = text.encode("utf-8")
    if not raw:
        return b"", 1.0
    if HAS_ZSTD:
        compressed = zstd.ZstdCompressor(level=6).compress(raw)
    else:
        compressed = zlib.compress(raw, level=6)
    ratio = round(len(raw) / max(len(compressed), 1), 2)
    return compressed, ratio


def decompress_payload(data: bytes) -> str:
    """Decompress payload produced by compress_payload."""
    if not data:
        return ""
    if HAS_ZSTD:
        try:
            return zstd.ZstdDecompressor().decompress(data).decode("utf-8")
        except Exception:
            return zlib.decompress(data).decode("utf-8")
    return zlib.decompress(data).decode("utf-8")


class Message(models.Model):
    """Store-and-forward message with automatic compression & delta sync hash."""

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    class SyncStatus(models.TextChoices):
        LOCAL = "local", "Local"
        QUEUED = "queued", "Queued for Satellite"
        SYNCED = "synced", "Synced"

    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    subject = models.CharField(max_length=200)
    body = models.TextField()
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.NORMAL
    )
    is_announcement = models.BooleanField(default=False)
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="replies",
    )
    read_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through="MessageReadReceipt",
        related_name="read_messages",
    )
    compressed_body = models.BinaryField(null=True, blank=True)
    sync_status = models.CharField(
        max_length=10, choices=SyncStatus.choices, default=SyncStatus.QUEUED
    )
    sync_hash = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[{self.priority}] {self.subject}"

    def save(self, *args, **kwargs) -> None:
        compressed, _ = compress_payload(self.body)
        self.compressed_body = compressed
        digest_src = f"{self.station_id}:{self.sender_id}:{self.subject}:{self.body}"
        self.sync_hash = hashlib.sha256(digest_src.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)

    @property
    def compression_ratio(self) -> float:
        raw_len = len((self.body or "").encode("utf-8"))
        comp_len = len(self.compressed_body or b"")
        return round(raw_len / max(comp_len, 1), 2) if raw_len else 1.0


class MessageReadReceipt(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["message", "user"]


class Announcement(models.Model):
    """Station-wide or HQ broadcast bulletin."""

    class Priority(models.TextChoices):
        NORMAL = "normal", "Normal"
        IMPORTANT = "important", "Important"
        CRITICAL = "critical", "Critical"

    station = models.ForeignKey(
        "stations.Station",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="announcements",
    )
    title = models.CharField(max_length=200)
    body = models.TextField()
    priority = models.CharField(
        max_length=12, choices=Priority.choices, default=Priority.NORMAL
    )
    posted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_pinned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_pinned", "-created_at"]

    def __str__(self) -> str:
        return self.title


class TaskBoard(models.Model):
    """Shared low-bandwidth Kanban task board."""

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="task_boards"
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")

    def __str__(self) -> str:
        return f"{self.title} ({self.station.code})"


class TaskItem(models.Model):
    """Individual task card on a shared board."""

    class Status(models.TextChoices):
        TODO = "todo", "To Do"
        IN_PROGRESS = "in_progress", "In Progress"
        REVIEW = "review", "Review"
        DONE = "done", "Done"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    board = models.ForeignKey(TaskBoard, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="board_tasks",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.TODO
    )
    priority = models.CharField(
        max_length=10, choices=Priority.choices, default=Priority.MEDIUM
    )
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_board_tasks",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["status", "-priority", "due_date"]

    def __str__(self) -> str:
        return f"{self.title} [{self.status}]"


class SyncLog(models.Model):
    """Audit and bandwidth usage log for satellite delta-sync transmissions."""

    class Direction(models.TextChoices):
        UPLOAD = "upload", "Station → HQ"
        DOWNLOAD = "download", "HQ → Station"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    station = models.ForeignKey(
        "stations.Station", on_delete=models.CASCADE, related_name="sync_logs"
    )
    direction = models.CharField(max_length=10, choices=Direction.choices)
    data_type = models.CharField(max_length=64)
    records_count = models.IntegerField(default=0)
    bytes_transferred = models.IntegerField(default=0)
    compression_ratio = models.FloatField(null=True, blank=True)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    error_message = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"{self.station.code} {self.direction} {self.data_type} ({self.status})"
