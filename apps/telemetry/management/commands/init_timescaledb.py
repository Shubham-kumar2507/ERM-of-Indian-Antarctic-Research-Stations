"""Management command to convert telemetry_sensorreading into a TimescaleDB hypertable."""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    """Initialize TimescaleDB hypertable on PostgreSQL when extension is available."""

    help = (
        "Create TimescaleDB hypertable for telemetry_sensorreading (PostgreSQL only)."
    )

    def handle(self, *args: object, **options: object) -> None:
        if connection.vendor != "postgresql":
            self.stdout.write(
                f"Skipping TimescaleDB init: database vendor is '{connection.vendor}'."
            )
            return

        with connection.cursor() as cursor:
            cursor.execute("CREATE EXTENSION IF NOT EXISTS timescaledb;")
            cursor.execute(
                """
                SELECT create_hypertable(
                    'telemetry_sensorreading',
                    'timestamp',
                    if_not_exists => TRUE,
                    migrate_data => TRUE
                );
                """
            )
        self.stdout.write(
            self.style.SUCCESS(
                "TimescaleDB hypertable configured for telemetry_sensorreading."
            )
        )
