"""Comprehensive integration tests covering all 13 AntarcticaMS platform domains."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import AccountProfile, Role
from apps.environmental.models import ComplianceReport, WasteRecord
from apps.health.models import MedicalRecord
from apps.inventory.models import InventoryItem, ItemCategory
from apps.maintenance.models import (
    Asset,
    AssetCategory,
    PredictiveMaintenanceFlag,
    WorkOrder,
)
from apps.messaging.models import Message, SyncLog, decompress_payload
from apps.personnel.models import ExpeditionMember
from apps.research.models import ResearchProject, SampleLog
from apps.safety.models import FieldParty, SOSAlert
from apps.safety.tasks import check_overdue_parties
from apps.stations.models import Station
from apps.telemetry.models import Alert, AlertRule, Sensor, SensorReading
from apps.telemetry.tasks import check_alert_rules

User = get_user_model()


class AntarcticaPlatformIntegrationTests(TestCase):
    """End-to-end tests across mission control, IoT, RBAC, crypto, AI, and exports."""

    def setUp(self) -> None:
        self.bharati = Station.objects.create(
            code="bharati",
            name="Bharati",
            latitude=-69.4072,
            longitude=76.1956,
            diesel_capacity_liters=180000.0,
        )
        self.maitri = Station.objects.create(
            code="maitri",
            name="Maitri",
            latitude=-70.7667,
            longitude=11.7333,
            diesel_capacity_liters=140000.0,
        )
        self.hq_admin = User.objects.create_user("hq_cmd", password="pw", is_staff=True)
        AccountProfile.objects.create(user=self.hq_admin, role=Role.HQ_ADMIN)

        self.doctor = User.objects.create_user("doc_bh", password="pw")
        AccountProfile.objects.create(
            user=self.doctor, role=Role.DOCTOR, station=self.bharati
        )

        self.scientist = User.objects.create_user("sci_bh", password="pw")
        AccountProfile.objects.create(
            user=self.scientist, role=Role.SCIENTIST, station=self.bharati
        )

    def test_mission_control_energy_and_digital_twin_views(self) -> None:
        self.client.force_login(self.hq_admin)
        for url_name in (
            "dashboard:mission_control",
            "dashboard:energy",
            "dashboard:digital_twin",
            "dashboard:ticker",
        ):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200)

    def test_telemetry_ingest_and_alert_rule_triggering(self) -> None:
        sensor = Sensor.objects.create(
            station=self.maitri,
            code="maitri-power-test",
            name="Maitri Power Load",
            sensor_type="power_load",
            unit="kW",
        )
        AlertRule.objects.create(
            station=self.maitri,
            sensor_type="power_load",
            condition=AlertRule.Condition.ABOVE,
            threshold_value=150.0,
            severity="critical",
            message_template="{sensor} overloaded at {value}",
        )
        resp = self.client.post(
            "/api/telemetry/readings/ingest/",
            {"sensor_code": sensor.code, "value": 182.5},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(SensorReading.objects.filter(sensor=sensor).count(), 1)

        check_alert_rules()
        self.assertTrue(
            Alert.objects.filter(station=self.maitri, severity="critical").exists()
        )

    def test_encrypted_medical_and_passport_fields_and_rbac(self) -> None:
        member = ExpeditionMember.objects.create(
            user=self.scientist,
            station=self.bharati,
            team_type=ExpeditionMember.TeamType.WINTERING,
            designation="Glaciologist",
            passport_number="IND-998877",
        )
        record = MedicalRecord.objects.create(
            member=member,
            blood_group="A+",
            notes="Confidential clinical note: mild altitude adaptation",
        )

        # Verify raw database column stores encrypted prefix rather than plaintext
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT passport_number FROM personnel_expeditionmember WHERE id = %s",
                [member.pk],
            )
            raw_passport = cursor.fetchone()[0]
            cursor.execute(
                "SELECT notes FROM health_medicalrecord WHERE id = %s",
                [record.pk],
            )
            raw_notes = cursor.fetchone()[0]

        self.assertTrue(raw_passport.startswith("enc::"))
        self.assertNotIn("IND-998877", raw_passport)
        self.assertTrue(raw_notes.startswith("enc::"))
        self.assertNotIn("Confidential clinical note", raw_notes)

        # Verify transparent decryption via ORM
        member.refresh_from_db()
        record.refresh_from_db()
        self.assertEqual(member.passport_number, "IND-998877")
        self.assertIn("Confidential clinical note", record.notes)

        # Verify RBAC: Scientist cannot read medical records API; Doctor can
        self.client.force_login(self.scientist)
        self.assertEqual(
            self.client.get("/api/health-medical/records/").status_code, 403
        )

        self.client.force_login(self.doctor)
        self.assertEqual(
            self.client.get("/api/health-medical/records/").status_code, 200
        )

    def test_sos_trigger_and_overdue_field_party_task(self) -> None:
        self.client.force_login(self.scientist)
        resp = self.client.post(
            reverse("safety:sos"),
            {
                "action": "trigger_sos",
                "station_id": self.bharati.pk,
                "alert_type": "weather",
                "location_description": "Sector North",
                "message": "Whiteout stranded snowmobile",
            },
        )
        self.assertEqual(resp.status_code, 302)
        sos = SOSAlert.objects.get(station=self.bharati)
        self.assertEqual(sos.escalation_steps.count(), 3)

        party = FieldParty.objects.create(
            station=self.bharati,
            name="Ice Recon Overdue",
            leader=self.scientist,
            purpose="Traverse",
            departure_date=timezone.now() - timedelta(hours=12),
            expected_return=timezone.now() - timedelta(hours=1),
            status=FieldParty.Status.DEPLOYED,
        )
        check_overdue_parties()
        party.refresh_from_db()
        self.assertEqual(party.status, FieldParty.Status.OVERDUE)
        self.assertTrue(
            Alert.objects.filter(
                station=self.bharati, title__icontains="Field party overdue"
            ).exists()
        )

    def test_low_bandwidth_compression_and_delta_sync(self) -> None:
        self.client.force_login(self.hq_admin)
        long_text = "Bharati power telemetry and cargo manifest update. " * 20
        msg = Message.objects.create(
            station=self.bharati,
            sender=self.hq_admin,
            subject="Delta Sync Payload",
            body=long_text,
            sync_status=Message.SyncStatus.QUEUED,
        )
        self.assertGreater(msg.compression_ratio, 1.5)
        self.assertEqual(decompress_payload(bytes(msg.compressed_body)), long_text)
        self.assertEqual(len(msg.sync_hash), 64)

        resp = self.client.post(
            "/api/messaging/sync/trigger/",
            {"station": "bharati"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        msg.refresh_from_db()
        self.assertEqual(msg.sync_status, Message.SyncStatus.SYNCED)
        self.assertTrue(SyncLog.objects.filter(station=self.bharati).exists())

    def test_ai_nl_query_and_fuel_forecast(self) -> None:
        Sensor.objects.create(
            station=self.maitri,
            code="maitri-power-ai",
            name="Power Load",
            sensor_type="power_load",
            unit="kW",
        )
        SensorReading.objects.create(
            sensor=Sensor.objects.get(code="maitri-power-ai"),
            value=135.4,
            timestamp=timezone.now(),
        )
        self.client.force_login(self.hq_admin)
        resp = self.client.post(
            "/api/ai/query/",
            {"query": "Show me Maitri's power usage this week"},
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["intent"], "power")
        self.assertEqual(data["station"], "maitri")
        self.assertIn("135.4", data["answer"])

        fuel_resp = self.client.get("/api/ai/fuel-forecast/bharati/")
        self.assertEqual(fuel_resp.status_code, 200)
        self.assertIn("days_remaining", fuel_resp.json())

    def test_predictive_maintenance_inventory_environmental_and_exports(self) -> None:
        cat = AssetCategory.objects.create(name="Generators")
        asset = Asset.objects.create(
            station=self.bharati,
            category=cat,
            name="Backup Generator #2",
            asset_tag="BH-GEN-02",
        )
        flag = PredictiveMaintenanceFlag.objects.create(
            asset=asset,
            flag_type=PredictiveMaintenanceFlag.FlagType.TEMP_RISE,
            confidence=0.89,
            details="Coolant temp +11C above normal",
            recommended_action="Flush heat exchanger",
        )
        self.client.force_login(self.hq_admin)
        resp = self.client.post(f"/api/maintenance/predictive-flags/{flag.pk}/address/")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(WorkOrder.objects.filter(asset=asset).exists())

        inv_cat = ItemCategory.objects.create(name="Spares")
        InventoryItem.objects.create(
            station=self.bharati,
            category=inv_cat,
            name="Glow Plug",
            sku="BH-GP-01",
            current_quantity=Decimal("2"),
            minimum_quantity=Decimal("5"),
        )
        self.assertEqual(
            self.client.get("/api/inventory/low-stock/").json().__len__(), 1
        )

        WasteRecord.objects.create(
            station=self.bharati,
            waste_type=WasteRecord.WasteType.RECYCLABLE,
            quantity=Decimal("42.5"),
            disposal_method=WasteRecord.DisposalMethod.STORAGE,
            generated_date=timezone.now(),
        )
        comp_resp = self.client.post(
            "/api/environmental/compliance/auto-generate/",
            {"station": "bharati"},
            content_type="application/json",
        )
        self.assertEqual(comp_resp.status_code, 201)
        self.assertTrue(ComplianceReport.objects.filter(station=self.bharati).exists())

        # PDF, Excel, and CSV export verification
        pdf_resp = self.client.get(
            "/api/reports/export/?type=inventory_status&format=pdf"
        )
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.content.startswith(b"%PDF-"))

        xlsx_resp = self.client.get(
            "/api/reports/export/?type=inventory_status&format=excel"
        )
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertTrue(xlsx_resp.content.startswith(b"PK"))

        csv_resp = self.client.get(
            "/api/reports/export/?type=inventory_status&format=csv"
        )
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn(b"BH-GP-01", csv_resp.content)

    def test_seed_demo_command_is_idempotent(self) -> None:
        call_command("seed_demo")
        call_command("seed_demo")
        self.assertTrue(Station.objects.filter(code="bharati").exists())
        self.assertTrue(Station.objects.filter(code="maitri").exists())
        self.assertGreaterEqual(Sensor.objects.count(), 24)
        seeded_types = set(SampleLog.objects.values_list("sample_type", flat=True))
        self.assertEqual(seeded_types, set(SampleLog.SampleType.values))

    def test_research_portal_can_create_project_then_log_sample(self) -> None:
        self.client.force_login(self.scientist)
        page = self.client.get(reverse("research:projects"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'name="action" value="create_project"')
        self.assertContains(page, "Create your first research project")

        response = self.client.post(
            reverse("research:projects"),
            {
                "action": "create_project",
                "station_id": self.bharati.pk,
                "title": "Coastal snow chemistry survey",
                "institution": "NCPOR Goa",
                "discipline": ResearchProject.Discipline.GLACIOLOGY,
            },
        )
        self.assertRedirects(response, reverse("research:projects"))
        project = ResearchProject.objects.get(title="Coastal snow chemistry survey")

        response = self.client.post(
            reverse("research:projects"),
            {
                "action": "log_sample",
                "project_id": project.pk,
                "sample_id": "BH-SNOW-TEST-001",
                "sample_type": SampleLog.SampleType.OTHER,
                "collection_location": "Broknes Peninsula, site C-2",
                "description": "Surface snow sample collected for ion analysis.",
                "quantity": "250 g",
                "storage_conditions": "-20°C freezer",
            },
        )
        self.assertRedirects(response, reverse("research:projects"))
        sample = SampleLog.objects.get(sample_id="BH-SNOW-TEST-001")
        self.assertEqual(sample.project, project)
        self.assertEqual(sample.station, self.bharati)
        self.assertEqual(sample.collector, self.scientist)

        page = self.client.get(reverse("research:projects"))
        self.assertContains(page, "Coastal snow chemistry survey")
        self.assertContains(page, "BH-SNOW-TEST-001")
        for sample_type, label in SampleLog.SampleType.choices:
            self.assertContains(page, f'value="{sample_type}">{label}</option>')

    def test_all_futuristic_hud_pages_render_cleanly(self) -> None:
        call_command("seed_demo")
        self.client.force_login(self.hq_admin)
        routes = [
            reverse("dashboard:mission_control"),
            reverse("dashboard:energy"),
            reverse("dashboard:digital_twin"),
            reverse("telemetry:dashboard"),
            reverse("telemetry:alerts"),
            reverse("inventory:list"),
            reverse("inventory:expiring"),
            reverse("logistics:expeditions"),
            reverse("personnel:roster"),
            reverse("health:teleconsultation"),
            reverse("safety:sos"),
            reverse("safety:field_parties"),
            reverse("research:projects"),
            reverse("maintenance:assets"),
            reverse("maintenance:work_orders"),
            reverse("environmental:waste"),
            reverse("environmental:compliance"),
            reverse("messaging:inbox"),
            reverse("messaging:task_board"),
            reverse("reports:list"),
            reverse("reports:generate"),
            reverse("accounts:profile"),
            reverse("accounts:security_admin"),
            reverse("stations:detail", kwargs={"code": "bharati"}),
        ]
        for url in routes:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url}")
