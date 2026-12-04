# AntarcticaMS

**Indian Antarctic Remote Management System**

A deployment-ready, offline-first platform for managing Indian Antarctic research stations (**Bharati** and **Maitri**) from **NCPOR HQ (Goa)** over intermittent satellite links.

## Features

1. **Mission Control Dashboard (`/dashboard/`)** — Live station status cards for Bharati & Maitri (temperature, wind chill, power load, fuel level, water & snow-melt supply, building & generator health), interactive 3D Antarctica globe with station & field-party markers, live scrolling event ticker, and alert center.
2. **IoT Telemetry & Monitoring (`/telemetry/`, `/api/telemetry/`)** — MQTT (`Mosquitto`) and HTTP sensor ingestion, TimescaleDB hypertable initialization (`init_timescaledb`), WebSockets via Django Channels, threshold alert rules, and z-score/moving-average anomaly detection.
3. **Energy & Utilities Management (`/dashboard/energy/`)** — Diesel, solar, and wind generation mix tracking, waste-heat recovery monitoring, and fuel burn-rate forecasting (*"Fuel lasts X days at current burn rate"*).
4. **Inventory & Logistics (`/inventory/`, `/logistics/`)** — Stock catalog with expiry tracking, auto-reorder alerts, QR/barcode lookup, expedition cargo manifests, and ship/aircraft schedules.
5. **Personnel Management (`/personnel/`)** — Summer and wintering expedition rosters, skill certifications, duty rosters, quarters, and handover tracking.
6. **Health & Telemedicine (`/medical/`)** — Field-level Fernet/AES encrypted medical records restricted by RBAC (`doctor`, `station_leader`, `hq_admin`), medicine stock register, mainland tele-consultation requests, and MEDEVAC workflows.
7. **Safety & Emergency Response (`/safety/`)** — SOS emergency button with multi-step escalation chain, field-party GPS check-ins, geofencing, blizzard/whiteout alerts, evacuation checklists, and emergency drills.
8. **Research Project Management (`/research/`)** — Antarctic research projects, permits, instrument bookings, ice-core/water sample logs, dataset uploads, and publication tracking.
9. **Equipment & Maintenance (`/maintenance/`)** — Asset registry, Kanban work orders, preventive maintenance schedules, and AI predictive maintenance flags.
10. **Environmental Compliance (`/environmental/`)** — Waste tracking & environmental impact log aligned with the Antarctic Treaty & Madrid Protocol (Annex III & V), ASPA/ASMA monitoring, and auto-generated compliance reports.
11. **Low-Bandwidth Communication (`/messaging/`)** — Store-and-forward messaging with zstd/zlib compression, SHA-256 delta sync logs, station announcements, and shared Kanban task boards.
12. **Administration, Security & Reports (`/accounts/security/`, `/reports/`)** — RBAC (`hq_admin`, `station_leader`, `engineer`, `scientist`, `doctor`, `logistics`, `viewer`), metadata-only audit log, HQ TOTP 2FA, and PDF / Excel (`.xlsx`) / CSV / JSON exports.
13. **AI Copilot & Digital Twin (`/dashboard/digital-twin/`, `/api/ai/query/`)** — Natural-language assistant (`"Show me Maitri's power usage this week"`), predictive risk advisories, and interactive station digital twin schematic.

## Quick Start (Docker Compose)

```bash
cp .env.example .env

# Station Mode (default — offline-first)
docker compose up --build

# Or HQ Mode (Goa — enforces 2FA TOTP)
STATION_MODE=hq docker compose up --build
```

Run migrations, TimescaleDB hypertable setup, and seed Bharati & Maitri demo data:

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py init_timescaledb
docker compose exec web python manage.py seed_demo
```

The demo seed is synthetic and can be re-run safely in a disposable development
database. It includes research projects and example rock, ice-core, water, soil,
biological, atmospheric, and other sample records. Do not run it against a
production database containing operational data.

## Deploy the HQ web app to Vercel

See [the Vercel deployment guide](docs/DEPLOY_VERCEL.md) for managed database
and Redis setup, environment variables, migrations, and runtime limitations.
Vercel hosts the serverless web app; it does not replace persistent station,
MQTT, or Celery services in Docker Compose.

## Local Development & Tests (SQLite Mode)

```bash
# Run full test suite without external PostgreSQL/Redis
TEST_DB_ENGINE=sqlite python -m pytest -v

# Run lint & formatting checks
ruff check .
black --check .
```

## Access URLs

- Landing page: `http://localhost:8000/`
- Mission Control HUD: `http://localhost:8000/dashboard/`
- Digital Twin: `http://localhost:8000/dashboard/digital-twin/`
- Energy & Fuel Forecast: `http://localhost:8000/dashboard/energy/`
- Health Check (JSON/HTML): `http://localhost:8000/health/` & `http://localhost:8000/api/health/`
- Admin: `http://localhost:8000/admin/`
