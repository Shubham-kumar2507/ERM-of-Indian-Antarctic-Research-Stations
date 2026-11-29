"""AI copilot query parser, fuel burn-rate forecaster, predictive alerts, and digital twin helpers."""

from __future__ import annotations

import re
from datetime import timedelta
from typing import Any

from django.db.models import Avg, F, Max, Min
from django.utils import timezone

from apps.stations.models import Station


def _latest_sensor_values(station: Station) -> dict[str, dict[str, Any]]:
    """Return latest reading metadata keyed by sensor_type for a station."""
    from apps.telemetry.models import Sensor

    result: dict[str, dict[str, Any]] = {}
    sensors = Sensor.objects.filter(station=station, is_active=True)
    for sensor in sensors:
        latest = sensor.readings.order_by("-timestamp").first()
        if latest is None:
            continue
        # Keep the primary reading per sensor_type, or average if multiple
        if sensor.sensor_type not in result:
            result[sensor.sensor_type] = {
                "sensor_code": sensor.code,
                "name": sensor.name,
                "value": round(latest.value, 2),
                "unit": sensor.unit,
                "quality": latest.quality,
                "timestamp": latest.timestamp.isoformat(),
                "min_threshold": sensor.min_threshold,
                "max_threshold": sensor.max_threshold,
            }
    return result


def get_fuel_forecast(station_id: int) -> dict[str, Any]:
    """Compute fuel stock remaining and burn-rate forecast for a station."""
    from apps.telemetry.models import SensorReading

    station = Station.objects.get(pk=station_id)
    capacity = station.diesel_capacity_liters or 120000.0
    now = timezone.now()
    week_ago = now - timedelta(days=7)

    readings = list(
        SensorReading.objects.filter(
            sensor__station=station,
            sensor__sensor_type="fuel_level",
            timestamp__gte=week_ago,
        )
        .order_by("timestamp")
        .values_list("value", "timestamp")
    )

    if not readings:
        latest = (
            SensorReading.objects.filter(
                sensor__station=station, sensor__sensor_type="fuel_level"
            )
            .order_by("-timestamp")
            .first()
        )
        current_pct = latest.value if latest else 72.0
        daily_drop_pct = 0.65
    else:
        current_pct = readings[-1][0]
        first_val, first_ts = readings[0]
        last_val, last_ts = readings[-1]
        elapsed_days = max((last_ts - first_ts).total_seconds() / 86400.0, 1.0)
        drop_pct = (first_val - last_val) / elapsed_days
        # Ignore refuel jumps (negative drop) by falling back to nominal winter burn rate
        daily_drop_pct = drop_pct if 0.05 <= drop_pct <= 10.0 else 0.72

    liters_remaining = round((current_pct / 100.0) * capacity, 1)
    daily_burn_liters = round((daily_drop_pct / 100.0) * capacity, 1)
    days_remaining = int(round(current_pct / max(daily_drop_pct, 0.05)))

    projection = []
    for day in range(0, 15):
        proj_pct = max(0.0, round(current_pct - day * daily_drop_pct, 1))
        projection.append(
            {
                "day": (now + timedelta(days=day)).strftime("%b %d"),
                "fuel_pct": proj_pct,
            }
        )

    status = "nominal"
    if days_remaining < 20 or current_pct < 25:
        status = "critical"
    elif days_remaining < 45 or current_pct < 40:
        status = "warning"

    return {
        "station_code": station.code,
        "station_name": station.name,
        "current_pct": round(current_pct, 1),
        "capacity_liters": capacity,
        "liters_remaining": liters_remaining,
        "daily_burn_pct": round(daily_drop_pct, 2),
        "daily_burn_liters": daily_burn_liters,
        "days_remaining": days_remaining,
        "status": status,
        "summary": (
            f"Fuel lasts ~{days_remaining} days at current burn rate "
            f"({daily_burn_liters:,.0f} L/day)."
        ),
        "projection": projection,
    }


def get_power_summary(station_id: int, days: int = 7) -> dict[str, Any]:
    """Summarize diesel, solar, wind generation, total power load, and waste-heat recovery."""
    from apps.telemetry.models import SensorReading

    station = Station.objects.get(pk=station_id)
    now = timezone.now()
    since = now - timedelta(days=days)
    power_types = [
        "power_load",
        "diesel_output",
        "solar_output",
        "wind_output",
        "generator_health",
        "snow_melt",
    ]
    stats: dict[str, dict[str, Any]] = {}
    for ptype in power_types:
        qs = SensorReading.objects.filter(
            sensor__station=station,
            sensor__sensor_type=ptype,
            timestamp__gte=since,
        )
        agg = qs.aggregate(avg=Avg("value"), min=Min("value"), max=Max("value"))
        latest = qs.order_by("-timestamp").first()
        stats[ptype] = {
            "current": round(latest.value, 2) if latest else 0.0,
            "avg": round(agg["avg"] or 0.0, 2),
            "min": round(agg["min"] or 0.0, 2),
            "max": round(agg["max"] or 0.0, 2),
        }

    diesel_kw = stats["diesel_output"]["current"]
    solar_kw = stats["solar_output"]["current"]
    wind_kw = stats["wind_output"]["current"]
    total_gen = max(diesel_kw + solar_kw + wind_kw, 0.01)
    renewable_share = round(((solar_kw + wind_kw) / total_gen) * 100, 1)

    # Time series buckets (last 24 points of power_load + renewables)
    load_series = list(
        SensorReading.objects.filter(
            sensor__station=station,
            sensor__sensor_type="power_load",
            timestamp__gte=since,
        )
        .order_by("timestamp")
        .values("timestamp", "value")
    )[-48:]

    return {
        "station_code": station.code,
        "station_name": station.name,
        "window_days": days,
        "metrics": stats,
        "total_generation_kw": round(total_gen, 2),
        "renewable_share_pct": renewable_share,
        "waste_heat_recovery_kw": round(diesel_kw * 0.38, 1),
        "series": [
            {
                "t": item["timestamp"].strftime("%m-%d %H:%M"),
                "value": round(item["value"], 2),
            }
            for item in load_series
        ],
    }


def get_station_summary(station_id: int) -> dict[str, Any]:
    """Comprehensive live operational summary for a station."""
    from apps.inventory.models import InventoryItem
    from apps.maintenance.models import PredictiveMaintenanceFlag, WorkOrder
    from apps.personnel.models import ExpeditionMember
    from apps.research.models import ResearchProject
    from apps.safety.models import FieldParty, SOSAlert, WeatherAlert
    from apps.telemetry.models import Alert

    station = Station.objects.get(pk=station_id)
    latest = _latest_sensor_values(station)
    fuel = get_fuel_forecast(station.pk)

    buildings_total = station.buildings.count()
    buildings_ok = station.buildings.filter(status="operational").count()
    active_alerts = Alert.objects.filter(station=station, is_acknowledged=False)
    active_sos = SOSAlert.objects.filter(station=station, status="active").count()
    active_weather = WeatherAlert.objects.filter(
        station=station, is_active=True
    ).count()
    deployed_parties = FieldParty.objects.filter(
        station=station, status__in=["deployed", "returning", "overdue"]
    ).count()
    overdue_parties = FieldParty.objects.filter(
        station=station, status="overdue"
    ).count()
    personnel_present = ExpeditionMember.objects.filter(
        station=station, is_currently_present=True
    ).count()
    active_projects = ResearchProject.objects.filter(
        station=station, status="active"
    ).count()
    open_work_orders = WorkOrder.objects.filter(
        station=station, status__in=["open", "assigned", "in_progress"]
    ).count()
    pred_flags = PredictiveMaintenanceFlag.objects.filter(
        asset__station=station, is_addressed=False
    ).count()
    low_stock_count = InventoryItem.objects.filter(
        station=station, current_quantity__lte=F("minimum_quantity")
    ).count()

    return {
        "station": {
            "id": station.pk,
            "code": station.code,
            "name": station.name,
            "latitude": station.latitude,
            "longitude": station.longitude,
            "elevation": station.elevation,
            "status": station.operational_status,
            "occupancy": personnel_present or station.current_occupancy,
            "max_capacity": station.max_capacity,
            "bandwidth_kbps": station.bandwidth_kbps,
            "satellite_link_type": station.satellite_link_type,
        },
        "telemetry": latest,
        "fuel_forecast": fuel,
        "health": {
            "buildings_ok": buildings_ok,
            "buildings_total": buildings_total,
            "generator_health": latest.get("generator_health", {}).get("value", 96.0),
            "critical_alerts": active_alerts.filter(severity="critical").count(),
            "warning_alerts": active_alerts.filter(severity="warning").count(),
            "info_alerts": active_alerts.filter(severity="info").count(),
            "active_sos": active_sos,
            "active_weather_alerts": active_weather,
        },
        "operations": {
            "deployed_field_parties": deployed_parties,
            "overdue_field_parties": overdue_parties,
            "active_research_projects": active_projects,
            "open_work_orders": open_work_orders,
            "predictive_flags": pred_flags,
            "low_stock_items": low_stock_count,
        },
    }


def get_predictive_alerts(
    station_id: int | None = None, user: Any = None
) -> list[dict[str, Any]]:
    """Aggregate predictive advisories for fuel, equipment failure, and supply shortages."""
    from apps.inventory.models import InventoryItem
    from apps.maintenance.models import PredictiveMaintenanceFlag
    from apps.safety.models import FieldParty

    stations = Station.objects.filter(is_active=True)
    if user is not None:
        stations = stations.for_user(user)
    if station_id is not None:
        stations = stations.filter(pk=station_id)

    advisories: list[dict[str, Any]] = []
    today = timezone.now().date()

    for station in stations:
        fuel = get_fuel_forecast(station.pk)
        if fuel["days_remaining"] < 60:
            advisories.append(
                {
                    "category": "fuel",
                    "severity": (
                        "critical" if fuel["days_remaining"] < 25 else "warning"
                    ),
                    "confidence": 0.91,
                    "station": station.code,
                    "title": f"{station.name}: Fuel reserve {fuel['days_remaining']} days",
                    "detail": fuel["summary"],
                    "recommendation": "Optimize diesel-solar hybrid load and schedule next tanker transfer.",
                    "url": "/dashboard/energy/",
                }
            )

        for flag in PredictiveMaintenanceFlag.objects.filter(
            asset__station=station, is_addressed=False
        ).select_related("asset")[:5]:
            advisories.append(
                {
                    "category": "equipment",
                    "severity": "critical" if flag.confidence >= 0.8 else "warning",
                    "confidence": round(flag.confidence, 2),
                    "station": station.code,
                    "title": f"{flag.asset.name}: {flag.get_flag_type_display()}",
                    "detail": flag.details,
                    "recommendation": flag.recommended_action,
                    "url": "/maintenance/",
                }
            )

        low_items = InventoryItem.objects.filter(
            station=station, current_quantity__lte=F("minimum_quantity")
        )[:5]
        for item in low_items:
            advisories.append(
                {
                    "category": "supply",
                    "severity": "warning",
                    "confidence": 0.95,
                    "station": station.code,
                    "title": f"Supply shortage predicted: {item.name}",
                    "detail": f"Current stock {item.current_quantity} {item.unit} <= minimum {item.minimum_quantity} {item.unit}.",
                    "recommendation": "Include in upcoming IL-76 / expedition resupply cargo manifest.",
                    "url": "/inventory/",
                }
            )

        expiring = InventoryItem.objects.filter(
            station=station,
            expiry_date__isnull=False,
            expiry_date__lte=today + timedelta(days=14),
        )[:3]
        for item in expiring:
            days_left = (item.expiry_date - today).days
            advisories.append(
                {
                    "category": "expiry",
                    "severity": "warning" if days_left > 3 else "critical",
                    "confidence": 1.0,
                    "station": station.code,
                    "title": f"Expiring stock: {item.name} ({days_left}d)",
                    "detail": f"Batch {item.batch_number or 'N/A'} expires on {item.expiry_date}.",
                    "recommendation": "Prioritize consumption or schedule retrograde disposal.",
                    "url": "/inventory/expiring/",
                }
            )

        for party in FieldParty.objects.filter(station=station, status="overdue"):
            advisories.append(
                {
                    "category": "safety",
                    "severity": "critical",
                    "confidence": 0.99,
                    "station": station.code,
                    "title": f"Overdue field party: {party.name}",
                    "detail": f"Expected return {party.expected_return:%Y-%m-%d %H:%M UTC} has elapsed.",
                    "recommendation": "Initiate HF radio / Iridium check-in immediately.",
                    "url": "/safety/",
                }
            )

    severity_rank = {"critical": 0, "warning": 1, "info": 2}
    advisories.sort(
        key=lambda a: (severity_rank.get(a["severity"], 9), -a["confidence"])
    )
    return advisories


def get_digital_twin_data(station_id: int) -> dict[str, Any]:
    """Build complete digital twin systems graph for interactive visualization."""
    summary = get_station_summary(station_id)
    power = get_power_summary(station_id, days=3)
    station = Station.objects.get(pk=station_id)

    buildings = [
        {
            "id": b.pk,
            "name": b.name,
            "type": b.building_type,
            "status": b.status,
            "has_heating": b.has_heating,
            "temperature_zone": b.temperature_zone,
            "capacity": b.capacity,
        }
        for b in station.buildings.all()
    ]
    zones = [
        {
            "id": z.pk,
            "name": z.name,
            "type": z.zone_type,
            "restricted": z.is_restricted,
        }
        for z in station.zones.all()
    ]
    assets = [
        {
            "id": a.pk,
            "tag": a.asset_tag,
            "name": a.name,
            "status": a.status,
            "criticality": a.criticality,
            "category": a.category.name,
        }
        for a in station.assets.select_related("category").all()
    ]

    return {
        "station": summary["station"],
        "subsystems": {
            "power_grid": {
                "load_kw": power["metrics"]["power_load"]["current"],
                "diesel_kw": power["metrics"]["diesel_output"]["current"],
                "solar_kw": power["metrics"]["solar_output"]["current"],
                "wind_kw": power["metrics"]["wind_output"]["current"],
                "renewable_share_pct": power["renewable_share_pct"],
                "generator_health_pct": summary["health"]["generator_health"],
            },
            "thermal_water": {
                "building_temp_c": summary["telemetry"]
                .get("building_temp", {})
                .get("value", 20.5),
                "ambient_temp_c": summary["telemetry"]
                .get("temperature", {})
                .get("value", -18.0),
                "wind_chill_c": summary["telemetry"]
                .get("wind_chill", {})
                .get("value", -28.0),
                "water_level_pct": summary["telemetry"]
                .get("water_level", {})
                .get("value", 82.0),
                "snow_melt_l": summary["telemetry"]
                .get("snow_melt", {})
                .get("value", 1450.0),
                "waste_heat_recovery_kw": power["waste_heat_recovery_kw"],
            },
            "fuel": summary["fuel_forecast"],
        },
        "buildings": buildings,
        "zones": zones,
        "assets": assets,
        "predictive_alerts": get_predictive_alerts(station_id=station.pk),
    }


def parse_nl_query(query_text: str, user: Any = None) -> dict[str, Any]:
    """Parse natural-language questions into live station ORM queries and structured responses."""
    text = (query_text or "").strip()
    lower = text.lower()

    accessible = Station.objects.filter(is_active=True)
    if user is not None:
        accessible = accessible.for_user(user)
    stations_list = list(accessible)

    target_station: Station | None = None
    for st in stations_list:
        if st.code.lower() in lower or st.name.lower() in lower:
            target_station = st
            break
    if target_station is None and stations_list:
        target_station = stations_list[0]

    # Parse timeframe
    days = 7
    if any(k in lower for k in ("today", "24h", "24 hour", "now")):
        days = 1
    elif any(k in lower for k in ("month", "30 day")):
        days = 30
    elif match := re.search(r"(\d+)\s*days?", lower):
        days = min(max(int(match.group(1)), 1), 90)

    if not target_station:
        return {
            "query": text,
            "intent": "none",
            "answer": "No active stations are accessible for this account.",
            "metrics": {},
            "series": [],
            "links": [],
        }

    # Intent routing
    if any(
        k in lower
        for k in (
            "power",
            "energy",
            "solar",
            "wind",
            "diesel",
            "kw",
            "load",
            "generator",
        )
    ):
        power = get_power_summary(target_station.pk, days=days)
        m = power["metrics"]
        answer = (
            f"{target_station.name} ({days}d window): Current power load is "
            f"{m['power_load']['current']} kW (avg {m['power_load']['avg']} kW, peak {m['power_load']['max']} kW). "
            f"Generation mix — Diesel: {m['diesel_output']['current']} kW, Solar: {m['solar_output']['current']} kW, "
            f"Wind: {m['wind_output']['current']} kW ({power['renewable_share_pct']}% renewable). "
            f"Waste-heat recovery: {power['waste_heat_recovery_kw']} kW."
        )
        return {
            "query": text,
            "intent": "power",
            "station": target_station.code,
            "timeframe_days": days,
            "answer": answer,
            "metrics": m,
            "series": power["series"],
            "links": [{"label": "Energy & Utilities", "url": "/dashboard/energy/"}],
        }

    if any(k in lower for k in ("fuel", "burn", "reserve", "tank")):
        fuel = get_fuel_forecast(target_station.pk)
        return {
            "query": text,
            "intent": "fuel",
            "station": target_station.code,
            "answer": (
                f"{target_station.name} fuel tank is at {fuel['current_pct']}% "
                f"({fuel['liters_remaining']:,.0f} L remaining). {fuel['summary']}"
            ),
            "metrics": fuel,
            "series": fuel["projection"],
            "links": [{"label": "Fuel Forecast", "url": "/dashboard/energy/"}],
        }

    if any(k in lower for k in ("alert", "warning", "critical", "alarm", "predict")):
        from apps.telemetry.models import Alert

        alerts = Alert.objects.filter(
            station=target_station, is_acknowledged=False
        ).order_by("-created_at")[:5]
        predictive = get_predictive_alerts(station_id=target_station.pk)
        lines = [f"[{a.severity.upper()}] {a.title}" for a in alerts]
        answer = (
            f"{target_station.name} has {alerts.count()} unacknowledged alert(s) and "
            f"{len(predictive)} predictive risk advisory(ies). "
            + (
                "Latest: " + "; ".join(lines)
                if lines
                else "All telemetry alerts acknowledged."
            )
        )
        return {
            "query": text,
            "intent": "alerts",
            "station": target_station.code,
            "answer": answer,
            "metrics": {
                "unacknowledged": [
                    {"title": a.title, "severity": a.severity} for a in alerts
                ],
                "predictive": predictive[:5],
            },
            "series": [],
            "links": [{"label": "Alert Center", "url": "/telemetry/alerts/"}],
        }

    if any(
        k in lower
        for k in ("stock", "inventory", "supply", "expir", "medicine", "food", "cargo")
    ):
        from apps.inventory.models import InventoryItem

        low = list(
            InventoryItem.objects.filter(
                station=target_station, current_quantity__lte=F("minimum_quantity")
            ).values("name", "current_quantity", "minimum_quantity", "unit")[:6]
        )
        expiring = list(
            InventoryItem.objects.filter(
                station=target_station,
                expiry_date__isnull=False,
                expiry_date__lte=timezone.now().date() + timedelta(days=30),
            ).values("name", "expiry_date")[:6]
        )
        answer = (
            f"{target_station.name} inventory check: {len(low)} low-stock item(s) below reorder threshold "
            f"and {len(expiring)} item(s) expiring within 30 days."
        )
        return {
            "query": text,
            "intent": "inventory",
            "station": target_station.code,
            "answer": answer,
            "metrics": {"low_stock": low, "expiring": expiring},
            "series": [],
            "links": [{"label": "Inventory Catalog", "url": "/inventory/"}],
        }

    if any(
        k in lower
        for k in ("weather", "temp", "wind", "blizzard", "chill", "snow", "water")
    ):
        summary = get_station_summary(target_station.pk)
        t = summary["telemetry"]
        temp = t.get("temperature", {}).get("value", "N/A")
        wc = t.get("wind_chill", {}).get("value", "N/A")
        ws = t.get("wind_speed", {}).get("value", "N/A")
        water = t.get("water_level", {}).get("value", "N/A")
        melt = t.get("snow_melt", {}).get("value", "N/A")
        answer = (
            f"{target_station.name} environmental snapshot: Ambient Temp {temp}°C, "
            f"Wind Chill {wc}°C, Wind Speed {ws} km/h, Water Storage {water}%, Snow-Melt Output {melt} L."
        )
        return {
            "query": text,
            "intent": "weather",
            "station": target_station.code,
            "answer": answer,
            "metrics": t,
            "series": [],
            "links": [{"label": "Telemetry Sensors", "url": "/telemetry/"}],
        }

    if any(
        k in lower
        for k in (
            "party",
            "parties",
            "field",
            "sos",
            "safety",
            "personnel",
            "crew",
            "team",
        )
    ):
        from apps.personnel.models import ExpeditionMember
        from apps.safety.models import FieldParty

        parties = FieldParty.objects.filter(
            station=target_station, status__in=["deployed", "returning", "overdue"]
        )
        crew = ExpeditionMember.objects.filter(
            station=target_station, is_currently_present=True
        ).count()
        party_names = (
            ", ".join(f"{p.name} ({p.status})" for p in parties) or "None deployed"
        )
        answer = (
            f"{target_station.name} currently has {crew} expedition members on base. "
            f"Active field parties ({parties.count()}): {party_names}."
        )
        return {
            "query": text,
            "intent": "safety_personnel",
            "station": target_station.code,
            "answer": answer,
            "metrics": {"crew_present": crew, "active_parties": parties.count()},
            "series": [],
            "links": [
                {"label": "Field Safety", "url": "/safety/field-parties/"},
                {"label": "Personnel Roster", "url": "/personnel/"},
            ],
        }

    # Default comprehensive station briefing
    summary = get_station_summary(target_station.pk)
    t = summary["telemetry"]
    answer = (
        f"{target_station.name} ({target_station.code}) Status: "
        f"{target_station.operational_status.upper()}. "
        f"Crew: {summary['station']['occupancy']}/{summary['station']['max_capacity']}. "
        f"Temp: {t.get('temperature', {}).get('value', 'N/A')}°C | "
        f"Power Load: {t.get('power_load', {}).get('value', 'N/A')} kW | "
        f"Fuel: {summary['fuel_forecast']['current_pct']}% (~{summary['fuel_forecast']['days_remaining']}d). "
        f"Active Alerts: {summary['health']['critical_alerts']} critical, {summary['health']['warning_alerts']} warning."
    )
    return {
        "query": text,
        "intent": "summary",
        "station": target_station.code,
        "answer": answer,
        "metrics": summary,
        "series": [],
        "links": [
            {"label": "Mission Control", "url": "/dashboard/"},
            {"label": "Digital Twin", "url": "/dashboard/digital-twin/"},
        ],
    }
