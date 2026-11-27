"""
HQ-mode settings.

HQ runs at NCPOR, Goa with reliable internet. It aggregates data from all
stations and provides management dashboards.
"""

from .base import *  # noqa: F401, F403

STATION_MODE = "hq"

# HQ sees all stations — no station scoping.
STATION_SCOPED = False

# Session security — HQ has reliable HTTPS
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Sync settings
SYNC_ENABLED = True
SYNC_ROLE = "hub"  # This instance aggregates data from stations

# No bandwidth budget at HQ
SYNC_BANDWIDTH_BUDGET_BYTES = 0  # 0 = unlimited
