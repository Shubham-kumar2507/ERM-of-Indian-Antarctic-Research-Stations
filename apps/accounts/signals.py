"""Record model writes without storing model field contents."""

from __future__ import annotations

from typing import Any

from django.db.models import Model
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .middleware import get_current_actor
from .models import AuditEvent


def _record_event(instance: Model, action: str) -> None:
    """Persist audit metadata for a model instance."""
    module = instance.__class__.__module__
    if not module.startswith(
        ("apps.", "django.contrib.auth.", "django_otp.plugins.otp_totp.")
    ):
        return
    actor = get_current_actor()
    if actor is not None and not actor.is_authenticated:
        actor = None
    station_id = getattr(instance, "station_id", None)
    if instance._meta.label_lower == "stations.station":
        station_id = instance.pk if action != AuditEvent.Action.DELETE else None
    AuditEvent.objects.create(
        actor=actor,
        station_id=station_id,
        action=action,
        model_label=instance._meta.label_lower,
        object_id=str(instance.pk),
    )


@receiver(post_save, dispatch_uid="accounts.audit_post_save", weak=False)
def audit_model_save(
    sender: type[Model],
    instance: Model,
    created: bool,
    raw: bool = False,
    **kwargs: Any,
) -> None:
    """Record model creation and updates, excluding audit rows and fixtures."""
    if raw or sender is AuditEvent:
        return
    action = AuditEvent.Action.CREATE if created else AuditEvent.Action.UPDATE
    _record_event(instance, action)


@receiver(post_delete, dispatch_uid="accounts.audit_post_delete", weak=False)
def audit_model_delete(sender: type[Model], instance: Model, **kwargs: Any) -> None:
    """Record model deletion, excluding audit rows."""
    if sender is not AuditEvent:
        _record_event(instance, AuditEvent.Action.DELETE)


def audit_many_to_many(
    sender: type[Model],
    instance: Model,
    action: str,
    **kwargs: Any,
) -> None:
    """Record completed many-to-many relation changes."""
    if action in {"post_add", "post_remove", "post_clear"}:
        _record_event(instance, AuditEvent.Action.RELATION_UPDATE)
