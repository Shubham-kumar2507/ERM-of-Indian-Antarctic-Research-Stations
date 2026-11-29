"""Messaging app configuration."""

from django.apps import AppConfig


class MessagingConfig(AppConfig):
    """Low-bandwidth store-and-forward comms, announcements, task boards, delta sync."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.messaging"
    verbose_name = "Low-Bandwidth Comms"
