
"""
Local development settings — runs on SQLite with in-memory caching and channels.
Allows running the entire AntarcticaMS platform without external PostgreSQL/Redis.
"""

from .station import *  # noqa: F401, F403, F405

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Persistent SQLite database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    },
}

# Remove GIS app when using standard SQLite
INSTALLED_APPS = [
    app for app in INSTALLED_APPS if app != "django.contrib.gis"  # noqa: F405
]

# Use in-memory cache
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
}

# In-memory Channels
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    },
}
