"""
Test settings — uses standard PostgreSQL when available, falls back to SQLite.

For CI and Docker, tests use the full PostGIS stack. For quick local runs
without PostgreSQL, we use SQLite with a stub GIS backend.
"""

import os

from .base import *  # noqa: F401, F403

# Override database for testing
_test_db_engine = os.environ.get("TEST_DB_ENGINE", "")

if _test_db_engine == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        },
    }
    # Remove GIS app if using SQLite without SpatiaLite
    INSTALLED_APPS = [  # noqa: F811
        app for app in INSTALLED_APPS if app != "django.contrib.gis"  # noqa: F405
    ]
else:
    # Use PostGIS (default for CI and Docker)
    DATABASES = {
        "default": {
            "ENGINE": "django.contrib.gis.db.backends.postgis",
            "NAME": os.environ.get("POSTGRES_DB", "antarcticams_test"),
            "USER": os.environ.get("POSTGRES_USER", "antarcticams"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "antarcticams"),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        },
    }

STATION_MODE = "station"
STATION_SCOPED = True

# Use in-memory cache for tests (no Redis required)
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
}

# Faster password hashing in tests
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Disable debug in tests
DEBUG = False
