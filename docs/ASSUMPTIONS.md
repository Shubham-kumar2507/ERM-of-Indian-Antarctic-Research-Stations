# AntarcticaMS — Assumptions

> This document records configurable assumptions made where specific
> information about Indian Antarctic stations was unavailable. Each can be
> overridden via environment variables or Django settings.

## Infrastructure

| Assumption | Default | Override | Notes |
|---|---|---|---|
| Satellite bandwidth | 128 kbps shared | `SYNC_BANDWIDTH_BUDGET` env | Actual Inmarsat/VSAT link speeds unknown; conservative default |
| Link availability | 60 % uptime, variable | Sync engine link simulator | Intermittent due to weather, orbital gaps |
| Packet loss rate | 5 % | Link simulator config | Assumed for store-and-forward design |
| Round-trip latency | 600 ms | Link simulator config | Typical for geostationary satellite |

## Stations

| Assumption | Default | Notes |
|---|---|---|
| Active stations | Maitri, Bharati | Configurable; new stations added via admin, not code |
| Station crew size | ~25 per station | Used for capacity planning only |
| Field devices per station | ~10 | Tablets, rugged laptops for field use |
| Phase 1 demo stations | `DEMO-A`, `DEMO-B` | Synthetic records only; not a description of real station locations or operations |

## Software

| Assumption | Default | Notes |
|---|---|---|
| PostgreSQL version | 16 with PostGIS 3.4 + TimescaleDB 2.x | Via `timescale/timescaledb-ha:pg16` Docker image |
| Redis version | 7 | Alpine image |
| MQTT broker | Mosquitto 2 | Open listener for dev; TLS in production |
| Python version | 3.12 | As specified in tech stack |
| Django version | 5.x | As specified in tech stack |

## Security

| Assumption | Default | Notes |
|---|---|---|
| Medical data encryption | AES-256 field-level | Implementation in Phase 5 |
| 2FA at HQ | TOTP-based through an authenticator app | Users enroll on first HQ sign-in; protect HQ with HTTPS in deployment |
| Audit event contents | Actor, station, model, object ID, action, and timestamp only | Field values are intentionally excluded; ORM bulk writes and raw SQL bypass model signals |
| Station auth | Username + password | No internet for external OAuth |

## Legal / Regulatory

| Assumption | Notes |
|---|---|
| Antarctic Treaty compliance | Templates are configurable; actual legal text requires expert review |
| Indian Antarctic Act 2022 | Referenced but text not embedded; flagged for legal review |
| Environmental Protocol | Obligation templates are placeholders |

