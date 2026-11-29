"""Messaging Celery tasks for compression and store-and-forward delta sync."""

from __future__ import annotations

import json

from celery import shared_task
from django.utils import timezone


@shared_task(name="apps.messaging.tasks.compress_pending_messages")
def compress_pending_messages() -> str:
    """Compress un-compressed messages using zstandard/zlib."""
    from .models import Message, compress_payload

    pending = Message.objects.filter(compressed_body__isnull=True)
    updated = 0
    for msg in pending:
        compressed, _ = compress_payload(msg.body)
        msg.compressed_body = compressed
        msg.save(update_fields=["compressed_body"])
        updated += 1
    return f"Compressed {updated} pending message(s)"


@shared_task(name="apps.messaging.tasks.sync_messages")
def sync_messages() -> str:
    """Batch queued messages per station and log compressed delta-sync bytes."""
    from apps.stations.models import Station

    from .models import Message, SyncLog, compress_payload

    synced_total = 0
    for station in Station.objects.filter(is_active=True):
        queued = Message.objects.filter(
            station=station, sync_status=Message.SyncStatus.QUEUED
        )
        if not queued.exists():
            continue
        payload = [
            {
                "id": m.pk,
                "hash": m.sync_hash,
                "subject": m.subject,
                "priority": m.priority,
                "created_at": m.created_at.isoformat(),
            }
            for m in queued
        ]
        compressed, ratio = compress_payload(json.dumps(payload))
        count = len(payload)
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
        synced_total += count
    return f"Synced {synced_total} queued message(s)"
