"""
Management command: seed_demo

Seeds comprehensive deployment-ready demonstration data for Bharati and Maitri
stations across all 13 AntarcticaMS subsystems. Idempotent.
"""

from __future__ import annotations

import math
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.crypto import get_random_string

from apps.accounts.models import AccountProfile, Role
from apps.environmental.models import (
    ComplianceReport,
    EnvironmentalImpactLog,
    ProtectedAreaMonitoring,
    WasteRecord,
)
from apps.health.models import MedicalRecord, MedicineStock, TeleConsultation
from apps.inventory.models import InventoryItem, ItemCategory
from apps.logistics.models import (
    CargoManifest,
    Expedition,
    ShipmentSchedule,
    SupplyForecast,
)
from apps.maintenance.models import (
    Asset,
    AssetCategory,
    MaintenanceSchedule,
    PredictiveMaintenanceFlag,
    WorkOrder,
)
from apps.messaging.models import Announcement, Message, SyncLog, TaskBoard, TaskItem
from apps.personnel.models import DutyRoster, ExpeditionMember, SkillCertification
from apps.reports.models import ReportTemplate, ReportType
from apps.research.models import (
    Dataset,
    InstrumentBooking,
    Publication,
    ResearchProject,
    SampleLog,
)
from apps.safety.models import (
    EmergencyDrill,
    EvacuationChecklist,
    FieldCheckIn,
    FieldParty,
    GeoFence,
    WeatherAlert,
)
from apps.stations.models import Building, Station, Zone
from apps.telemetry.models import (
    Alert,
    AlertRule,
    AnomalyDetection,
    Sensor,
    SensorReading,
)


class Command(BaseCommand):
    """Populate Bharati and Maitri stations with full operational demo datasets."""

    help = "Seeds realistic Indian Antarctic Programme demo data for Bharati & Maitri."

    def handle(self, *args: object, **options: object) -> None:
        now = timezone.now()
        today = now.date()
        user_model = get_user_model()

        # 1. Stations: Bharati & Maitri
        bharati, _ = Station.objects.update_or_create(
            code="bharati",
            defaults={
                "name": "Bharati",
                "latitude": -69.4072,
                "longitude": 76.1956,
                "elevation": 35.0,
                "timezone": "Asia/Kolkata",
                "description": "India's third Antarctic research facility at Larsemann Hills.",
                "station_type": Station.StationType.PERMANENT,
                "max_capacity": 47,
                "current_occupancy": 24,
                "has_solar": True,
                "has_wind": True,
                "diesel_capacity_liters": 180000.0,
                "satellite_link_type": "C-Band VSAT + Iridium Certus",
                "bandwidth_kbps": 256,
                "operational_status": Station.OperationalStatus.OPERATIONAL,
                "last_supply_date": today - timedelta(days=95),
                "next_supply_date": today + timedelta(days=45),
            },
        )
        maitri, _ = Station.objects.update_or_create(
            code="maitri",
            defaults={
                "name": "Maitri",
                "latitude": -70.7667,
                "longitude": 11.7333,
                "elevation": 117.0,
                "timezone": "UTC",
                "description": "India's permanent research observatory at Schirmacher Oasis.",
                "station_type": Station.StationType.PERMANENT,
                "max_capacity": 35,
                "current_occupancy": 21,
                "has_solar": True,
                "has_wind": True,
                "diesel_capacity_liters": 140000.0,
                "satellite_link_type": "Ku-Band VSAT + Inmarsat",
                "bandwidth_kbps": 128,
                "operational_status": Station.OperationalStatus.OPERATIONAL,
                "last_supply_date": today - timedelta(days=110),
                "next_supply_date": today + timedelta(days=38),
            },
        )
        stations = [bharati, maitri]

        # 2. Buildings & Zones
        for st in stations:
            for b_name, b_type, cap in [
                (
                    "Main Living & Command Wing",
                    Building.BuildingType.RESIDENTIAL,
                    st.max_capacity,
                ),
                ("Atmospheric & Glaciology Lab", Building.BuildingType.LABORATORY, 12),
                (
                    "CHP Powerhouse & Boiler Module",
                    Building.BuildingType.POWER_PLANT,
                    4,
                ),
                ("Station Medical Bay", Building.BuildingType.MEDICAL, 6),
                ("Cold Storage & Vehicle Hangar", Building.BuildingType.GARAGE, 6),
            ]:
                Building.objects.get_or_create(
                    station=st,
                    name=b_name,
                    defaults={
                        "building_type": b_type,
                        "capacity": cap,
                        "status": Building.Status.OPERATIONAL,
                        "temperature_zone": (
                            "cold_storage"
                            if b_type == Building.BuildingType.GARAGE
                            else "heated"
                        ),
                        "has_heating": b_type != Building.BuildingType.GARAGE,
                    },
                )
            for z_name, z_type, restr in [
                ("Operations & Satcom Deck", Zone.ZoneType.OPERATIONS, True),
                ("Science & Sample Vault", Zone.ZoneType.SCIENCE, False),
                ("Fuel Farm & Generator Perimeter", Zone.ZoneType.RESTRICTED, True),
            ]:
                Zone.objects.get_or_create(
                    station=st,
                    name=z_name,
                    defaults={"zone_type": z_type, "is_restricted": restr},
                )

        # 3. Demo Role Accounts
        accounts_spec = [
            ("hq-commander", "Dr. Aarav Kulkarni", Role.HQ_ADMIN, None, True),
            ("bharati-leader", "Cdr. Vikram Nair", Role.STATION_LEADER, bharati, False),
            ("maitri-leader", "Dr. Meera Deshmukh", Role.STATION_LEADER, maitri, False),
            ("maitri-engineer", "Rohan Verma", Role.ENGINEER, maitri, False),
            ("bharati-doctor", "Dr. Ananya Sen", Role.DOCTOR, bharati, False),
            ("bharati-scientist", "Dr. Kabir Rao", Role.SCIENTIST, bharati, False),
            ("hq-logistics", "Priya Menon", Role.LOGISTICS, None, False),
        ]
        created_users = {}
        for uname, full_name, role, st, is_staff in accounts_spec:
            parts = full_name.split(" ", 1)
            user, created = user_model.objects.get_or_create(
                username=uname,
                defaults={
                    "first_name": parts[0],
                    "last_name": parts[1] if len(parts) > 1 else "",
                    "is_staff": is_staff,
                },
            )
            if created:
                pwd = get_random_string(20)
                user.set_password(pwd)
                user.save(update_fields=["password"])
                self.stdout.write(f"  Created user {uname} (password: {pwd})")
            AccountProfile.objects.update_or_create(
                user=user, defaults={"role": role, "station": st}
            )
            created_users[uname] = user

        # 4. Telemetry Sensors + 7 Days Historical Readings
        sensor_specs = [
            ("temp-ext", "Ambient Temperature", "temperature", "°C", -18.5, -35.0, 5.0),
            (
                "wind-spd",
                "Anemometer Wind Speed",
                "wind_speed",
                "km/h",
                44.0,
                0.0,
                85.0,
            ),
            ("wind-chill", "Wind Chill Index", "wind_chill", "°C", -29.0, -45.0, 0.0),
            (
                "power-load",
                "Station Power Load",
                "power_load",
                "kW",
                142.0,
                40.0,
                210.0,
            ),
            (
                "diesel-gen",
                "Diesel CHP Output",
                "diesel_output",
                "kW",
                96.0,
                0.0,
                180.0,
            ),
            ("solar-pv", "Solar Array Output", "solar_output", "kW", 22.0, 0.0, 60.0),
            ("wind-turb", "Wind Turbine Output", "wind_output", "kW", 28.0, 0.0, 75.0),
            ("fuel-tank", "Main Diesel Tank", "fuel_level", "%", 74.0, 25.0, 100.0),
            (
                "water-tank",
                "Potable Water Reserve",
                "water_level",
                "%",
                83.0,
                30.0,
                100.0,
            ),
            ("snow-melt", "Snow-Melt Output", "snow_melt", "L", 1480.0, 400.0, 3000.0),
            (
                "gen-health",
                "Primary Generator Health",
                "generator_health",
                "%",
                94.5,
                75.0,
                100.0,
            ),
            (
                "bldg-temp",
                "Living Wing Indoor Temp",
                "building_temp",
                "°C",
                20.8,
                16.0,
                26.0,
            ),
        ]
        for st in stations:
            for suffix, name, stype, unit, base_val, min_t, max_t in sensor_specs:
                sensor, _ = Sensor.objects.update_or_create(
                    code=f"{st.code}-{suffix}",
                    defaults={
                        "station": st,
                        "name": name,
                        "sensor_type": stype,
                        "unit": unit,
                        "min_threshold": min_t,
                        "max_threshold": max_t,
                        "location_description": f"{st.name} Automated Telemetry Bus",
                    },
                )
                if not sensor.readings.exists():
                    bulk = []
                    for step in range(
                        48
                    ):  # 48 samples across last 7 days (~3.5h interval)
                        ts = now - timedelta(hours=(47 - step) * 3.5)
                        if stype == "fuel_level":
                            val = base_val + (47 - step) * 0.09
                        else:
                            val = base_val + math.sin(step / 3.0) * (
                                max(abs(base_val) * 0.08, 1.5)
                            )
                        bulk.append(
                            SensorReading(
                                sensor=sensor,
                                value=round(val, 2),
                                timestamp=ts,
                                quality=SensorReading.Quality.GOOD,
                            )
                        )
                    SensorReading.objects.bulk_create(bulk)

                AnomalyDetection.objects.get_or_create(
                    sensor=sensor,
                    defaults={
                        "algorithm": AnomalyDetection.Algorithm.ZSCORE,
                        "parameters": {"z_threshold": 3.0},
                    },
                )

            AlertRule.objects.get_or_create(
                station=st,
                sensor_type="wind_speed",
                defaults={
                    "condition": AlertRule.Condition.ABOVE,
                    "threshold_value": 85.0,
                    "severity": "warning",
                    "message_template": "{sensor} high wind warning: {value} km/h",
                },
            )
            Alert.objects.get_or_create(
                station=st,
                title=f"{st.name} Katabatic Wind Gust Watch",
                defaults={
                    "severity": "warning",
                    "message": "Sustained gusts approaching 72 km/h across runway sector.",
                },
            )

        # 5. Inventory & Logistics
        cat_food, _ = ItemCategory.objects.get_or_create(
            name="Provisions & Rations", defaults={"icon": "🥫"}
        )
        cat_med, _ = ItemCategory.objects.get_or_create(
            name="Medical Consumables", defaults={"icon": "💊"}
        )
        cat_spares, _ = ItemCategory.objects.get_or_create(
            name="Generator Spares", defaults={"icon": "⚙️"}
        )

        InventoryItem.objects.get_or_create(
            sku="BH-FOOD-001",
            defaults={
                "station": bharati,
                "category": cat_food,
                "name": "Freeze-Dried Expedition Rations",
                "unit": InventoryItem.Unit.BOXES,
                "current_quantity": Decimal("180.00"),
                "minimum_quantity": Decimal("60.00"),
                "maximum_quantity": Decimal("300.00"),
                "expiry_date": today + timedelta(days=240),
                "barcode": "890123400011",
                "is_perishable": True,
                "storage_location": "Cold Pantry A2",
            },
        )
        InventoryItem.objects.get_or_create(
            sku="MT-SPAR-014",
            defaults={
                "station": maitri,
                "category": cat_spares,
                "name": "CAT 3512B Oil Filter Cartridges",
                "unit": InventoryItem.Unit.PCS,
                "current_quantity": Decimal("4.00"),
                "minimum_quantity": Decimal("8.00"),
                "maximum_quantity": Decimal("24.00"),
                "barcode": "890123400099",
                "storage_location": "Powerhouse Rack B",
            },
        )
        InventoryItem.objects.get_or_create(
            sku="BH-MED-007",
            defaults={
                "station": bharati,
                "category": cat_med,
                "name": "IV Ringer Lactate Packs",
                "unit": InventoryItem.Unit.BOXES,
                "current_quantity": Decimal("12.00"),
                "minimum_quantity": Decimal("10.00"),
                "expiry_date": today + timedelta(days=11),
                "is_perishable": True,
                "barcode": "890123400207",
                "storage_location": "Medical Vault Shelf 1",
            },
        )

        exp, _ = Expedition.objects.get_or_create(
            expedition_number="IND-ANT-45",
            defaults={
                "name": "45th Indian Scientific Expedition to Antarctica",
                "season": "2026-27",
                "departure_date": now + timedelta(days=18),
                "arrival_date": now + timedelta(days=38),
                "status": Expedition.Status.LOADING,
                "transport_type": Expedition.Transport.SHIP,
                "vessel_name": "MV Vasiliy Golovnin",
                "origin": "Mormugao Port, Goa",
                "destination": "Bharati & Maitri Ice Shelf",
            },
        )
        CargoManifest.objects.get_or_create(
            expedition=exp,
            description="Wintering Fuel & Aviation ATF Drums",
            defaults={
                "quantity": Decimal("400"),
                "weight_kg": Decimal("82000"),
                "priority": CargoManifest.Priority.CRITICAL,
            },
        )
        ShipmentSchedule.objects.get_or_create(
            name="DROMLAN IL-76 Airbridge Leg 2",
            defaults={
                "transport_type": Expedition.Transport.AIRCRAFT,
                "origin": "Cape Town",
                "destination": "Novo Airbase (Maitri)",
                "scheduled_departure": now + timedelta(days=12),
                "scheduled_arrival": now + timedelta(days=12, hours=6),
                "status": ShipmentSchedule.Status.SCHEDULED,
            },
        )
        SupplyForecast.objects.get_or_create(
            station=maitri,
            item_category=cat_spares,
            forecast_date=today,
            defaults={
                "current_stock": Decimal("4"),
                "daily_consumption_rate": Decimal("0.20"),
                "days_remaining": 20,
                "reorder_needed": True,
            },
        )

        # 6. Personnel & Health
        member_leader, _ = ExpeditionMember.objects.get_or_create(
            user=created_users["bharati-leader"],
            defaults={
                "station": bharati,
                "team_type": ExpeditionMember.TeamType.WINTERING,
                "designation": "Station Leader",
                "department": "Command",
                "date_of_arrival": today - timedelta(days=120),
                "expected_departure": today + timedelta(days=240),
                "accommodation_details": "Cabin A-01",
                "blood_group": "O+",
                "passport_number": "Z9988123",
                "is_currently_present": True,
                "handover_status": ExpeditionMember.HandoverStatus.COMPLETED,
            },
        )
        member_eng, _ = ExpeditionMember.objects.get_or_create(
            user=created_users["maitri-engineer"],
            defaults={
                "station": maitri,
                "team_type": ExpeditionMember.TeamType.WINTERING,
                "designation": "Chief Power Systems Engineer",
                "department": "Engineering",
                "date_of_arrival": today - timedelta(days=90),
                "expected_departure": today + timedelta(days=270),
                "accommodation_details": "Bunk M-08",
                "blood_group": "B+",
                "passport_number": "Z7744210",
                "is_currently_present": True,
                "handover_status": ExpeditionMember.HandoverStatus.IN_PROGRESS,
            },
        )
        SkillCertification.objects.get_or_create(
            member=member_leader,
            skill_name="Polar Search & Rescue Lead",
            defaults={
                "certification_body": "NIMAS / NCPOR",
                "issued_date": today - timedelta(days=200),
            },
        )
        DutyRoster.objects.get_or_create(
            member=member_eng,
            date=today,
            defaults={
                "station": maitri,
                "shift": DutyRoster.Shift.DAY,
                "duty_type": "CHP Powerhouse Watch",
            },
        )
        MedicalRecord.objects.get_or_create(
            member=member_leader,
            defaults={
                "blood_group": "O+",
                "medical_fitness_status": MedicalRecord.FitnessStatus.FIT,
                "last_medical_exam_date": today - timedelta(days=130),
                "notes": "Cleared for Class-1 polar wintering duty; annual ECG nominal.",
            },
        )
        MedicineStock.objects.get_or_create(
            station=bharati,
            name="Dexamethasone 4mg",
            defaults={
                "generic_name": "Dexamethasone",
                "category": MedicineStock.Category.EMERGENCY,
                "quantity": 80,
                "expiry_date": today + timedelta(days=300),
            },
        )
        TeleConsultation.objects.get_or_create(
            patient=member_eng,
            station=maitri,
            chief_complaint="Mild cold-induced bronchial irritation post outdoor generator check",
            defaults={
                "requesting_doctor": created_users["bharati-doctor"],
                "vitals": {"bp": "122/78", "temp_c": "36.9", "spo2": "97%"},
                "preliminary_diagnosis": "Cold air bronchospasm; recommend warm humidifier & inhaler.",
                "mainland_doctor_name": "Dr. S. Krishnan (AIIMS Delhi)",
                "priority": TeleConsultation.Priority.ROUTINE,
            },
        )

        # 7. Safety & Field Parties
        party, _ = FieldParty.objects.get_or_create(
            station=maitri,
            name="Schirmacher Glaciology Recon Alpha",
            defaults={
                "leader": created_users["maitri-engineer"],
                "purpose": "GPR ice-thickness transect across Lake Priyadarshini basin",
                "departure_date": now - timedelta(hours=5),
                "expected_return": now + timedelta(hours=4),
                "status": FieldParty.Status.DEPLOYED,
            },
        )
        FieldCheckIn.objects.get_or_create(
            party=party,
            checked_in_by=created_users["maitri-engineer"],
            defaults={
                "latitude": -70.7745,
                "longitude": 11.7481,
                "conditions": "Light drift snow, visibility 3 km, all members nominal",
                "all_members_ok": True,
            },
        )
        GeoFence.objects.get_or_create(
            station=maitri,
            name="Schirmacher 15km Safe Perimeter",
            defaults={
                "boundary_coordinates": [
                    [-70.70, 11.60],
                    [-70.85, 11.60],
                    [-70.85, 11.90],
                    [-70.70, 11.90],
                ]
            },
        )
        WeatherAlert.objects.get_or_create(
            station=bharati,
            title="Approaching Low-Pressure Blizzard Front",
            defaults={
                "alert_type": WeatherAlert.AlertType.BLIZZARD,
                "severity": WeatherAlert.Severity.WARNING,
                "description": "Visibility expected to drop below 200m with 90 km/h gusts over next 12h.",
            },
        )
        EmergencyDrill.objects.get_or_create(
            station=bharati,
            drill_type=EmergencyDrill.DrillType.EVACUATION,
            scheduled_date=now + timedelta(days=5),
            defaults={
                "status": EmergencyDrill.Status.SCHEDULED,
                "participants_count": 24,
            },
        )
        EvacuationChecklist.objects.get_or_create(
            station=bharati,
            name="Whiteout Shelter-in-Place Protocol",
            defaults={
                "checklist_items": [
                    {
                        "item": "Verify all field parties inside perimeter",
                        "responsible_role": "Station Leader",
                        "is_completed": True,
                    },
                    {
                        "item": "Lock external hatches & switch CHP backup",
                        "responsible_role": "Engineer",
                        "is_completed": False,
                    },
                ]
            },
        )

        # 8. Research Projects
        proj, _ = ResearchProject.objects.get_or_create(
            station=bharati,
            title="Larsemann Hills Paleoclimate Ice-Core Isotope Study",
            defaults={
                "description": "High-resolution oxygen isotope profiling across coastal blue-ice cores.",
                "principal_investigator": created_users["bharati-scientist"],
                "institution": "NCPOR Goa",
                "discipline": ResearchProject.Discipline.GLACIOLOGY,
                "status": ResearchProject.Status.ACTIVE,
                "start_date": today - timedelta(days=60),
                "permit_number": "ANT-PERMIT-2026-014",
                "permit_valid_until": today + timedelta(days=300),
                "objectives": "Reconstruct 2,000-year coastal temperature variability.",
            },
        )
        InstrumentBooking.objects.get_or_create(
            station=bharati,
            project=proj,
            instrument_name="Picarro Cavity Ring-Down Isotope Analyzer",
            defaults={
                "booked_by": created_users["bharati-scientist"],
                "start_datetime": now + timedelta(hours=2),
                "end_datetime": now + timedelta(hours=8),
                "purpose": "Batch run #4 coastal ice samples",
                "status": InstrumentBooking.Status.APPROVED,
            },
        )
        SampleLog.objects.get_or_create(
            sample_id="BH-ICE-2026-041",
            defaults={
                "project": proj,
                "station": bharati,
                "sample_type": SampleLog.SampleType.ICE_CORE,
                "collection_date": now - timedelta(days=2),
                "collection_location": "Broknes Peninsula Sector 3",
                "latitude": -69.392,
                "longitude": 76.218,
                "collector": created_users["bharati-scientist"],
                "description": "Blue-ice core section collected for oxygen isotope profiling.",
                "storage_conditions": "-25°C Core Freezer",
                "quantity": "1.2m core section",
            },
        )
        research_sample_specs = [
            (
                "BH-ROCK-2026-012",
                SampleLog.SampleType.ROCK,
                "Stornes Peninsula, west transect",
                "Granite surface specimen collected for mineral composition analysis.",
                "Dry, sealed specimen container",
                "0.8 kg",
            ),
            (
                "BH-WATER-2026-006",
                SampleLog.SampleType.WATER,
                "Freshwater lake outlet, Sector 2",
                "Surface water aliquot collected for ionic and isotope analysis.",
                "4°C laboratory refrigerator",
                "500 mL",
            ),
            (
                "BH-SOIL-2026-018",
                SampleLog.SampleType.SOIL,
                "Broknes Peninsula, site B-4",
                "Top-layer sediment collected for particle-size analysis.",
                "Sealed, ambient dry storage",
                "250 g",
            ),
            (
                "BH-BIO-2026-003",
                SampleLog.SampleType.BIOLOGICAL,
                "Shallow lake margin, Sector 1",
                "Synthetic demonstration record for a microbial mat specimen.",
                "4°C, sterile sample vial",
                "1 vial",
            ),
            (
                "BH-ATM-2026-009",
                SampleLog.SampleType.ATMOSPHERIC,
                "Bharati meteorology mast",
                "Air filter cassette collected for aerosol particle analysis.",
                "Sealed, desiccated container",
                "1 filter cassette",
            ),
            (
                "BH-OTHER-2026-002",
                SampleLog.SampleType.OTHER,
                "Bharati laboratory, bench 3",
                "Reference material retained for instrument calibration.",
                "Follow laboratory handling protocol",
                "1 reference vial",
            ),
        ]
        for (
            sample_id,
            sample_type,
            location,
            description,
            storage,
            quantity,
        ) in research_sample_specs:
            SampleLog.objects.get_or_create(
                sample_id=sample_id,
                defaults={
                    "project": proj,
                    "station": bharati,
                    "sample_type": sample_type,
                    "collection_date": now - timedelta(days=1),
                    "collection_location": location,
                    "collector": created_users["bharati-scientist"],
                    "description": description,
                    "storage_conditions": storage,
                    "quantity": quantity,
                },
            )
        Dataset.objects.get_or_create(
            project=proj,
            title="Larsemann AWS Surface Radiation & Wind NetCDF (2026)",
            defaults={
                "station": bharati,
                "description": "Quality-controlled 10-minute meteorological flux records.",
                "format": Dataset.Format.NETCDF,
                "file_size": 4820120,
                "uploaded_by": created_users["bharati-scientist"],
                "is_public": True,
                "doi": "10.5281/zenodo.antarcticams.2026",
            },
        )
        Publication.objects.get_or_create(
            project=proj,
            title="Hybrid Microgrid Resilience at Indian Antarctic Stations",
            defaults={
                "authors": [{"name": "K. Rao"}, {"name": "A. Kulkarni"}],
                "journal": "Polar Science",
                "status": Publication.Status.ACCEPTED,
            },
        )

        # 9. Maintenance & Predictive Flags
        cat_gen, _ = AssetCategory.objects.get_or_create(name="Power Generators")
        cat_veh, _ = AssetCategory.objects.get_or_create(name="Tracked Polar Vehicles")
        gen_asset, _ = Asset.objects.get_or_create(
            asset_tag="MT-GEN-01",
            defaults={
                "station": maitri,
                "category": cat_gen,
                "name": "Caterpillar 3512B CHP Generator #1",
                "manufacturer": "Caterpillar",
                "model_number": "3512B",
                "status": Asset.Status.DEGRADED,
                "criticality": Asset.Criticality.CRITICAL,
                "location_description": "Maitri Powerhouse Bay 1",
            },
        )
        Asset.objects.get_or_create(
            asset_tag="BH-PB-300",
            defaults={
                "station": bharati,
                "category": cat_veh,
                "name": "PistenBully 300 Polar Snowcat",
                "manufacturer": "Kassbohrer",
                "model_number": "PB-300",
                "status": Asset.Status.OPERATIONAL,
                "criticality": Asset.Criticality.HIGH,
                "location_description": "Bharati Vehicle Hangar",
            },
        )
        MaintenanceSchedule.objects.get_or_create(
            asset=gen_asset,
            task_description="500-hour oil analysis and coolant glycol test",
            defaults={
                "frequency": MaintenanceSchedule.Frequency.MONTHLY,
                "next_due": now + timedelta(days=3),
            },
        )
        WorkOrder.objects.get_or_create(
            station=maitri,
            asset=gen_asset,
            title="Inspect coolant pump seal & exhaust manifold sensor",
            defaults={
                "description": "Routine winter readiness check after bearing vibration rise.",
                "work_type": WorkOrder.WorkType.PREVENTIVE,
                "priority": WorkOrder.Priority.HIGH,
                "status": WorkOrder.Status.IN_PROGRESS,
                "requested_by": created_users["maitri-engineer"],
                "scheduled_date": now,
            },
        )
        PredictiveMaintenanceFlag.objects.get_or_create(
            asset=gen_asset,
            flag_type=PredictiveMaintenanceFlag.FlagType.VIBRATION,
            defaults={
                "confidence": 0.87,
                "details": "Harmonic bearing vibration +14% over 72-hour baseline.",
                "recommended_action": "Schedule bearing inspection and oil filter swap within 72h.",
            },
        )

        # 10. Environmental Compliance
        WasteRecord.objects.get_or_create(
            station=bharati,
            waste_type=WasteRecord.WasteType.HAZARDOUS,
            defaults={
                "quantity": Decimal("145.5"),
                "unit": WasteRecord.Unit.KG,
                "disposal_method": WasteRecord.DisposalMethod.STORAGE,
                "generated_date": now - timedelta(days=3),
                "storage_location": "Annex III Retrograde Drum Yard",
                "notes": "Used engine oil & glycol sealed for MV Vasiliy Golovnin retrograde.",
            },
        )
        EnvironmentalImpactLog.objects.get_or_create(
            station=maitri,
            event_type=EnvironmentalImpactLog.EventType.VEHICLE,
            defaults={
                "severity": EnvironmentalImpactLog.Severity.NEGLIGIBLE,
                "date_occurred": now - timedelta(days=5),
                "location_description": "Ice-shelf route corridor",
                "description": "Minor snow-track compaction along designated convoy corridor.",
                "reported_by": created_users["maitri-engineer"],
                "status": EnvironmentalImpactLog.Status.RESOLVED,
            },
        )
        ProtectedAreaMonitoring.objects.get_or_create(
            station=bharati,
            designation_number="ASPA-174",
            defaults={
                "area_name": "Stornes, Larsemann Hills",
                "area_type": ProtectedAreaMonitoring.AreaType.ASPA,
                "monitoring_date": today - timedelta(days=4),
                "observer": created_users["bharati-scientist"],
                "observations": "Zero unauthorized entry; Adelie penguin nesting perimeter undisturbed.",
            },
        )
        ComplianceReport.objects.get_or_create(
            station=bharati,
            title="Bharati Monthly Madrid Protocol Audit",
            defaults={
                "report_type": ComplianceReport.ReportType.AUDIT,
                "period_start": today.replace(day=1),
                "period_end": today,
                "generated_by": created_users["bharati-leader"],
                "content": {"compliance_score": 98, "retrograde_ready_kg": 145.5},
                "status": ComplianceReport.Status.APPROVED,
            },
        )

        # 11. Low-Bandwidth Messaging & Task Board
        Message.objects.get_or_create(
            subject="Daily Satellite Sync Window Confirmed (04:00 & 16:00 UTC)",
            defaults={
                "station": bharati,
                "sender": created_users["hq-commander"],
                "body": "C-Band VSAT burst window active. Prioritize telemetry deltas and telemedicine attachments.",
                "priority": Message.Priority.HIGH,
                "sync_status": Message.SyncStatus.SYNCED,
            },
        )
        Announcement.objects.get_or_create(
            title="45th Expedition Cargo Manifest Lock in 72 Hours",
            defaults={
                "posted_by": created_users["hq-logistics"],
                "body": "All station leaders please finalize urgent generator spares and medical cold-chain requests.",
                "priority": Announcement.Priority.IMPORTANT,
                "is_pinned": True,
            },
        )
        board, _ = TaskBoard.objects.get_or_create(
            station=bharati,
            title="Winter Readiness & Resupply Sprint",
        )
        TaskItem.objects.get_or_create(
            board=board,
            title="Verify snow-melter thermal glycol loop pressure",
            defaults={
                "status": TaskItem.Status.IN_PROGRESS,
                "priority": TaskItem.Priority.HIGH,
                "created_by": created_users["bharati-leader"],
            },
        )
        TaskItem.objects.get_or_create(
            board=board,
            title="Pack retrograde Annex III waste drums",
            defaults={
                "status": TaskItem.Status.TODO,
                "priority": TaskItem.Priority.MEDIUM,
                "created_by": created_users["bharati-leader"],
            },
        )
        SyncLog.objects.get_or_create(
            station=bharati,
            data_type="telemetry_delta",
            defaults={
                "direction": SyncLog.Direction.UPLOAD,
                "records_count": 480,
                "bytes_transferred": 14200,
                "compression_ratio": 4.6,
                "status": SyncLog.Status.COMPLETED,
                "completed_at": now,
            },
        )

        # 12. Report Templates
        ReportTemplate.objects.get_or_create(
            name="Daily Station Operations Digest",
            defaults={"report_type": ReportType.STATION_STATUS, "is_system": True},
        )
        ReportTemplate.objects.get_or_create(
            name="Antarctic Treaty Environmental Compliance Pack",
            defaults={
                "report_type": ReportType.ENVIRONMENTAL_COMPLIANCE,
                "is_system": True,
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                "AntarcticaMS seed_demo complete: Bharati & Maitri populated across all 13 modules."
            )
        )
