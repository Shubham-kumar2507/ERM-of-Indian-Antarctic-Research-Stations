"""
Management command: seed_phase0

Seeds minimal demo data for Phase 0 — verifies that the system boots
in both station and HQ modes with a healthy database.
"""

from __future__ import annotations

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Seed demo data for Phase 0."""

    help = "Seeds minimal demo data for Phase 0 and prints system info."

    def handle(self, *args: object, **options: object) -> None:
        """Print mode and confirm database connectivity."""
        mode = settings.STATION_MODE
        self.stdout.write(self.style.SUCCESS(f"AntarcticaMS Phase 0 — Mode: {mode}"))
        self.stdout.write(f"  Database: {settings.DATABASES['default']['NAME']}")
        self.stdout.write(f"  Debug: {settings.DEBUG}")

        # Quick DB check
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("SELECT version()")
            row = cursor.fetchone()
            if row:
                self.stdout.write(f"  PostgreSQL: {row[0][:60]}...")

        self.stdout.write(self.style.SUCCESS("Phase 0 seed complete."))
