"""
Station-mode settings.

A station runs at an Antarctic research base with no guaranteed internet.
Everything must work offline.
"""

from .base import *  # noqa: F401, F403

STATION_MODE = "station"

# Stations run a single-node setup; disable any HQ-only features.
# In station mode, we restrict data visibility to the local station.
STATION_SCOPED = True

# PWA / offline support
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30  # 30 days — long sessions for field use
SESSION_COOKIE_SECURE = False  # local network at the station; HTTPS optional
CSRF_COOKIE_SECURE = False

# Sync settings
SYNC_ENABLED = True
SYNC_ROLE = "origin"  # This instance originates data to HQ

# Bandwidth budget (bytes per day) — configurable assumption
SYNC_BANDWIDTH_BUDGET_BYTES = int(
    os.environ.get("SYNC_BANDWIDTH_BUDGET", str(50 * 1024 * 1024))  # noqa: F405
)
