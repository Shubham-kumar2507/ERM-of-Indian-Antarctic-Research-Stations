"""Seed synthetic stations and role-bearing users for the Phase 1 demo."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils.crypto import get_random_string

from apps.accounts.models import AccountProfile, Role
from apps.stations.models import Station


class Command(BaseCommand):
    """Create reproducible Phase 1 demo records with one-time credentials."""

    help = "Seed synthetic stations and demo accounts for Phase 1."

    def handle(self, *args: object, **options: object) -> None:
        user_model = get_user_model()
        stations = []
        for code, name in (
            ("DEMO-A", "Demo Station A"),
            ("DEMO-B", "Demo Station B"),
        ):
            station, _ = Station.objects.get_or_create(
                code=code,
                defaults={"name": name},
            )
            stations.append(station)

        demo_accounts = (
            ("demo-hq-admin", Role.HQ_ADMIN, None, True),
            ("demo-leader-a", Role.STATION_LEADER, stations[0], False),
            ("demo-engineer-b", Role.ENGINEER, stations[1], False),
        )
        for username, role, station, is_staff in demo_accounts:
            user, created = user_model.objects.get_or_create(
                username=username,
                defaults={"is_staff": is_staff},
            )
            if created:
                password = get_random_string(24)
                user.set_password(password)
                user.save(update_fields=("password",))
                self.stdout.write(f"  {username}: {password}")
            AccountProfile.objects.update_or_create(
                user=user,
                defaults={"role": role, "station": station},
            )

        self.stdout.write(
            self.style.SUCCESS(f"Phase 1 seed complete: {len(stations)} demo stations.")
        )
