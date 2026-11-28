"""Tests for station assignment scoping."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.accounts.models import AccountProfile, Role
from apps.stations.models import Station


class StationScopeTests(TestCase):
    def setUp(self) -> None:
        self.station_a = Station.objects.create(code="SCOPE-A", name="Scope A")
        self.station_b = Station.objects.create(code="SCOPE-B", name="Scope B")
        user_model = get_user_model()
        self.station_user = user_model.objects.create_user("scoped")
        AccountProfile.objects.create(
            user=self.station_user,
            role=Role.ENGINEER,
            station=self.station_a,
        )
        self.hq_viewer = user_model.objects.create_user("viewer")
        AccountProfile.objects.create(user=self.hq_viewer, role=Role.VIEWER)
        self.unassigned = user_model.objects.create_user("unassigned")

    def test_station_query_is_scoped_for_operational_user(self) -> None:
        self.assertEqual(
            list(Station.objects.for_user(self.station_user)),
            [self.station_a],
        )

    def test_hq_viewer_can_query_all_stations(self) -> None:
        self.assertCountEqual(
            Station.objects.for_user(self.hq_viewer),
            [self.station_a, self.station_b],
        )

    def test_unassigned_and_anonymous_users_fail_closed(self) -> None:
        self.assertFalse(Station.objects.for_user(self.unassigned).exists())
        self.assertFalse(Station.objects.for_user(None).exists())
