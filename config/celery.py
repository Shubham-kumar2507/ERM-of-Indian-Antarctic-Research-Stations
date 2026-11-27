"""Celery application for AntarcticaMS."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.station")

app = Celery("antarcticams")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
