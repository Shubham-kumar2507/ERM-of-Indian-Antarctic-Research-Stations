# AntarcticaMS 🏔️

**Indian Antarctic Remote Management System**

An offline-first platform for managing Indian Antarctic research stations
(Maitri, Bharati) from NCPOR HQ in Goa over intermittent satellite links.

## Architecture

- **One codebase, two modes**: `STATION_MODE=station` for Antarctic bases,
  `STATION_MODE=hq` for NCPOR headquarters.
- **Offline-first**: Every feature works without internet at the station.
- **Store-and-forward sync**: Priority-based data synchronization over
  satellite with conflict resolution.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 5, DRF |
| Database | PostgreSQL 16 + PostGIS + TimescaleDB + pgvector |
| Task Queue | Celery + Redis |
| Real-time | Django Channels, MQTT (Mosquitto) |
| Frontend | HTMX + Alpine.js (server-rendered, PWA) |
| Maps | MapLibre |
| Containers | Docker Compose |
| Testing | pytest-django |
| Linting | ruff, black |

## Quick Start

### Prerequisites

- Docker and Docker Compose v2+
- Git

### Run in Station Mode (default)

```bash
# Copy and configure environment
cp .env.example .env

# Start all services
docker compose up --build

# In another terminal — run migrations and seed
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_phase0
```

### Run in HQ Mode

```bash
STATION_MODE=hq docker compose up --build
```

### Access

- Landing page: http://localhost:8000/
- Health check: http://localhost:8000/health/
- Health API: http://localhost:8000/api/health/
- Admin: http://localhost:8000/admin/

### Run Tests

```bash
# Inside the container
docker compose exec web pytest

# Or locally with a running PostgreSQL + Redis
pip install -r requirements/dev.txt
pytest
```

### Lint

```bash
ruff check .
black --check .
```

## Project Structure

```
├── config/                 # Django project configuration
│   ├── settings/
│   │   ├── base.py         # Shared settings
│   │   ├── station.py      # Station-mode overrides
│   │   └── hq.py           # HQ-mode overrides
│   ├── urls.py
│   ├── wsgi.py
│   ├── asgi.py
│   └── celery.py
├── apps/
│   └── core/               # Health checks, shared utilities
├── templates/              # Base HTML templates (lightweight)
├── docker/                 # Docker support files
├── requirements/           # pip requirements (base + dev)
├── docs/                   # Documentation
│   └── ASSUMPTIONS.md      # Configurable assumptions
├── docker-compose.yml
├── Dockerfile
├── manage.py
└── pyproject.toml          # ruff, black, pytest config
```

## Phases

| Phase | Description | Status |
|---|---|---|
| 0 | Foundation | ✅ Complete |
| 1 | Core (accounts, roles, audit) | ⏳ Pending |
| 2 | Sync engine | ⏳ Pending |
| 3 | Assets and maintenance | ⏳ Pending |
| 4 | Telemetry and digital twin | ⏳ Pending |
| 5 | Safety and health | ⏳ Pending |
| 6 | Compliance and science data | ⏳ Pending |
| 7 | Logistics and voyage planner | ⏳ Pending |
| 8 | Knowledge and AI copilot | ⏳ Pending |
| 9 | Hardening and delivery | ⏳ Pending |

## Documentation

- [Assumptions](docs/ASSUMPTIONS.md) — Configurable defaults where real-world
  data was unavailable.

## License

Proprietary — NCPOR / Indian Antarctic Programme.
