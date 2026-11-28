"""Tests for Phase 1 authentication, authorization, and auditing."""

from __future__ import annotations

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse
from django_otp.oath import TOTP
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.accounts.admin import AuditEventAdmin
from apps.accounts.models import AccountProfile, AuditEvent, Role
from apps.accounts.permissions import user_has_role
from apps.stations.models import Station

User = get_user_model()


class AccountAccessTests(TestCase):
    def setUp(self) -> None:
        self.station_a = Station.objects.create(code="DEMO-A", name="Demo Station A")
        self.station_b = Station.objects.create(code="DEMO-B", name="Demo Station B")
        self.leader = User.objects.create_user("leader", password="field-test-pass")
        AccountProfile.objects.create(
            user=self.leader,
            station=self.station_a,
            role=Role.STATION_LEADER,
        )
        self.hq_admin = User.objects.create_user(
            "hq-admin",
            password="hq-test-password",
            is_staff=True,
        )
        AccountProfile.objects.create(user=self.hq_admin, role=Role.HQ_ADMIN)

    def test_role_permissions_are_enforced(self) -> None:
        self.assertTrue(user_has_role(self.hq_admin, Role.STATION_LEADER))
        self.assertFalse(user_has_role(self.leader, Role.HQ_ADMIN))
        self.assertFalse(
            user_has_role(User.objects.create_user("unassigned"), Role.HQ_ADMIN)
        )

    def test_station_user_sees_only_assigned_station(self) -> None:
        self.client.force_login(self.leader)
        response = self.client.get(reverse("stations:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Demo Station A")
        self.assertNotContains(response, "Demo Station B")

    def test_hq_admin_sees_all_stations(self) -> None:
        self.client.force_login(self.hq_admin)
        response = self.client.get(reverse("stations:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Demo Station A")
        self.assertContains(response, "Demo Station B")

    def test_station_users_cannot_create_station_configuration(self) -> None:
        self.client.force_login(self.leader)
        response = self.client.get(reverse("stations:create"))
        self.assertEqual(response.status_code, 403)

    def test_hq_admin_can_create_station_and_write_is_audited(self) -> None:
        self.client.force_login(self.hq_admin)
        response = self.client.post(
            reverse("stations:create"),
            {"code": "DEMO-C", "name": "Demo Station C", "is_active": "on"},
        )
        self.assertEqual(response.status_code, 302)
        event = AuditEvent.objects.filter(
            model_label="stations.station",
            object_id=str(Station.objects.get(code="DEMO-C").pk),
            action=AuditEvent.Action.CREATE,
        ).latest("created_at")
        self.assertEqual(event.actor, self.hq_admin)
        self.assertEqual(event.station_id, int(event.object_id))

    def test_model_updates_and_deletes_are_audited(self) -> None:
        station = Station.objects.create(code="DEMO-D", name="Demo Station D")
        station.name = "Demo Station D Updated"
        station.save()
        station_pk = station.pk
        station.delete()
        self.assertTrue(
            AuditEvent.objects.filter(
                model_label="stations.station",
                object_id=str(station_pk),
                action=AuditEvent.Action.UPDATE,
            ).exists()
        )
        self.assertTrue(
            AuditEvent.objects.filter(
                model_label="stations.station",
                object_id=str(station_pk),
                action=AuditEvent.Action.DELETE,
            ).exists()
        )

    def test_many_to_many_changes_are_audited(self) -> None:
        group = Group.objects.create(name="demo-group")
        self.leader.groups.add(group)
        self.assertEqual(
            AuditEvent.objects.filter(
                model_label="auth.user",
                object_id=str(self.leader.pk),
                action=AuditEvent.Action.RELATION_UPDATE,
            ).count(),
            1,
        )

    def test_station_viewer_audit_list_is_station_scoped(self) -> None:
        viewer = User.objects.create_user("station-viewer")
        AccountProfile.objects.create(
            user=viewer,
            role=Role.VIEWER,
            station=self.station_a,
        )
        request = RequestFactory().get("/admin/accounts/auditevent/")
        request.user = viewer
        queryset = AuditEventAdmin(AuditEvent, AdminSite()).get_queryset(request)
        self.assertTrue(
            all(event.station_id == self.station_a.pk for event in queryset)
        )

    def test_station_operational_role_requires_station(self) -> None:
        profile = AccountProfile(user=self.leader, role=Role.DOCTOR)
        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_login_page_and_authentication(self) -> None:
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Username")
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "leader", "password": "field-test-pass"},
        )
        self.assertEqual(response.status_code, 302)


@pytest.mark.django_db
@override_settings(STATION_MODE="hq")
def test_hq_requires_otp_and_can_enroll() -> None:
    user = User.objects.create_user("otp-user", password="hq-password")
    AccountProfile.objects.create(user=user, role=Role.HQ_ADMIN)
    client = Client()
    client.force_login(user)

    response = client.get(reverse("core:landing"))
    assert response.status_code == 302
    assert response.url == reverse("accounts:two_factor")

    setup_response = client.get(reverse("accounts:two_factor"))
    assert setup_response.status_code == 200
    device = TOTPDevice.objects.get(user=user, name="primary")
    assert not device.confirmed
    invalid_response = client.post(
        reverse("accounts:two_factor"),
        {"token": "not-a-code"},
    )
    assert invalid_response.status_code == 200
    assert not TOTPDevice.objects.get(pk=device.pk).confirmed
    token = str(TOTP(device.bin_key).token()).zfill(6)
    verified_response = client.post(
        reverse("accounts:two_factor"),
        {"token": token},
    )
    assert verified_response.status_code == 302
    assert device.__class__.objects.get(pk=device.pk).confirmed
    assert client.get(reverse("core:landing")).status_code == 200


class PhaseOneSeedTests(TestCase):
    def test_seed_command_is_repeatable_and_creates_demo_accounts(self) -> None:
        call_command("seed_phase1")
        call_command("seed_phase1")
        self.assertEqual(Station.objects.filter(code__startswith="DEMO-").count(), 2)
        self.assertEqual(AccountProfile.objects.count(), 3)
