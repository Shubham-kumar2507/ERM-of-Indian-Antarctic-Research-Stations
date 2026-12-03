"""
Base Django settings for AntarcticaMS.

Shared between station and HQ modes. Mode-specific overrides live in
station.py and hq.py.
"""

import importlib.util
import os
from pathlib import Path

from celery.schedules import crontab
from django.core.exceptions import ImproperlyConfigured

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "insecure-dev-key-change-me-in-production",
)
FIELD_ENCRYPTION_KEY = os.environ.get("FIELD_ENCRYPTION_KEY", "")
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() in ("true", "1", "yes")
ALLOWED_HOSTS: list[str] = os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",")

# ---------------------------------------------------------------------------
# Station mode flag
# ---------------------------------------------------------------------------
_IS_VERCEL = os.environ.get("VERCEL") == "1"
_VERCEL_DATABASE_URL = next(
    (
        os.environ[name]
        for name in (
            "POSTGRES_URL",
            "DATABASE_URL",
            "POSTGRES_URL_NON_POOLING",
            "DATABASE_URL_UNPOOLED",
        )
        if os.environ.get(name)
    ),
    None,
)
STATION_MODE: str = os.environ.get(
    "STATION_MODE",
    "hq" if _IS_VERCEL else "station",
)  # "station" | "hq"

if _IS_VERCEL:
    for required_setting in (
        "DJANGO_SECRET_KEY",
        "FIELD_ENCRYPTION_KEY",
    ):
        if not os.environ.get(required_setting):
            raise ImproperlyConfigured(
                f"{required_setting} must be configured for Vercel deployments."
            )
    if not _VERCEL_DATABASE_URL:
        raise ImproperlyConfigured(
            "A PostgreSQL URL must be configured for Vercel deployments."
        )

    VERCEL_HOSTS = [
        os.environ[name]
        for name in (
            "VERCEL_URL",
            "VERCEL_BRANCH_URL",
            "VERCEL_PROJECT_PRODUCTION_URL",
        )
        if os.environ.get(name)
    ]
    ALLOWED_HOSTS = [
        *(
            host.strip()
            for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
            if host.strip()
        ),
        *VERCEL_HOSTS,
    ]
    if not ALLOWED_HOSTS:
        raise ImproperlyConfigured(
            "Vercel must provide a deployment URL or DJANGO_ALLOWED_HOSTS."
        )
    CSRF_TRUSTED_ORIGINS = [
        *(
            origin.strip()
            for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
            if origin.strip()
        ),
        *(f"https://{host}" for host in VERCEL_HOSTS),
    ]
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# ---------------------------------------------------------------------------
# Application definition
# ---------------------------------------------------------------------------
_HAS_CHANNELS = importlib.util.find_spec("channels") is not None

INSTALLED_APPS = [
    # Django built-ins
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    *(["django.contrib.gis"] if not _IS_VERCEL else []),
    # Third-party
    "rest_framework",
    "django_extensions",
    "django_otp",
    "django_otp.plugins.otp_totp",
    *(["channels"] if _HAS_CHANNELS else []),
    # Project apps
    "apps.accounts.apps.AccountsConfig",
    "apps.stations.apps.StationsConfig",
    "apps.core",
    "apps.telemetry.apps.TelemetryConfig",
    "apps.inventory.apps.InventoryConfig",
    "apps.logistics.apps.LogisticsConfig",
    "apps.personnel.apps.PersonnelConfig",
    "apps.health.apps.HealthConfig",
    "apps.safety.apps.SafetyConfig",
    "apps.research.apps.ResearchConfig",
    "apps.maintenance.apps.MaintenanceConfig",
    "apps.environmental.apps.EnvironmentalConfig",
    "apps.messaging.apps.MessagingConfig",
    "apps.reports.apps.ReportsConfig",
    "apps.dashboard.apps.DashboardConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "apps.accounts.middleware.HQTwoFactorMiddleware",
    "apps.accounts.middleware.AuditActorMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.station_mode",
                "apps.accounts.context_processors.account_role",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database — PostGIS + TimescaleDB
# ---------------------------------------------------------------------------
_DATABASE_URL = (
    _VERCEL_DATABASE_URL if _IS_VERCEL else os.environ.get("DATABASE_URL")
)

if _DATABASE_URL:
    import dj_database_url

    _database = dj_database_url.parse(
        _DATABASE_URL,
        conn_max_age=0 if _IS_VERCEL else 60,
        conn_health_checks=not _IS_VERCEL,
    )
    _database["ENGINE"] = (
        "django.db.backends.postgresql"
        if _IS_VERCEL
        else "django.contrib.gis.db.backends.postgis"
    )
    DATABASES = {"default": _database}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.contrib.gis.db.backends.postgis",
            "NAME": os.environ.get("POSTGRES_DB", "antarcticams"),
            "USER": os.environ.get("POSTGRES_USER", "antarcticams"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "antarcticams"),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        },
    }

# ---------------------------------------------------------------------------
# Cache & Channels — Redis
# ---------------------------------------------------------------------------
REDIS_URL = os.environ.get("REDIS_URL") or (
    None if _IS_VERCEL else "redis://localhost:6379/0"
)

if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        },
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        },
    }

if REDIS_URL and importlib.util.find_spec("channels_redis") is not None:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {"hosts": [REDIS_URL]},
        },
    }
else:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        },
    }

# ---------------------------------------------------------------------------
# Celery
# ---------------------------------------------------------------------------
CELERY_BROKER_URL = os.environ.get(
    "CELERY_BROKER_URL",
    REDIS_URL or ("memory://" if _IS_VERCEL else "redis://localhost:6379/1"),
)
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND",
    REDIS_URL
    or ("cache+memory://" if _IS_VERCEL else "redis://localhost:6379/2"),
)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"

CELERY_BEAT_SCHEDULE = {
    "check-alert-rules": {
        "task": "apps.telemetry.tasks.check_alert_rules",
        "schedule": 60.0,
    },
    "detect-anomalies": {
        "task": "apps.telemetry.tasks.detect_anomalies",
        "schedule": 300.0,
    },
    "aggregate-readings": {
        "task": "apps.telemetry.tasks.aggregate_readings",
        "schedule": crontab(minute=0),
    },
    "check-expiring-items": {
        "task": "apps.inventory.tasks.check_expiring_items",
        "schedule": crontab(hour=6, minute=0),
    },
    "generate-reorder-alerts": {
        "task": "apps.inventory.tasks.generate_reorder_alerts",
        "schedule": crontab(hour=7, minute=0),
    },
    "calculate-supply-forecasts": {
        "task": "apps.logistics.tasks.calculate_supply_forecasts",
        "schedule": crontab(day_of_week=1, hour=3),
    },
    "check-overdue-parties": {
        "task": "apps.safety.tasks.check_overdue_parties",
        "schedule": 1800.0,
    },
    "generate-work-orders": {
        "task": "apps.maintenance.tasks.generate_work_orders_from_schedule",
        "schedule": crontab(hour=5, minute=0),
    },
    "check-warranty-expiry": {
        "task": "apps.maintenance.tasks.check_warranty_expiry",
        "schedule": crontab(day_of_week=0, hour=4),
    },
    "flag-overdue-maintenance": {
        "task": "apps.maintenance.tasks.flag_overdue_maintenance",
        "schedule": crontab(hour=5, minute=30),
    },
    "compress-messages": {
        "task": "apps.messaging.tasks.compress_pending_messages",
        "schedule": 600.0,
    },
    "sync-messages": {
        "task": "apps.messaging.tasks.sync_messages",
        "schedule": 900.0,
    },
    "generate-compliance-report": {
        "task": "apps.environmental.tasks.generate_compliance_report",
        "schedule": crontab(day_of_month=1, hour=2),
    },
    "generate-scheduled-reports": {
        "task": "apps.reports.tasks.generate_scheduled_reports",
        "schedule": crontab(hour=2, minute=0),
    },
    "cleanup-old-reports": {
        "task": "apps.reports.tasks.cleanup_old_reports",
        "schedule": crontab(day_of_month=1, hour=1),
    },
}

# ---------------------------------------------------------------------------
# MQTT (Mosquitto) — used by telemetry ingest
# ---------------------------------------------------------------------------
MQTT_BROKER_HOST = os.environ.get("MQTT_BROKER_HOST", "localhost")
MQTT_BROKER_PORT = int(os.environ.get("MQTT_BROKER_PORT", "1883"))

# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:mission_control"
LOGOUT_REDIRECT_URL = "core:landing"
OTP_TOTP_ISSUER = "AntarcticaMS"

# ---------------------------------------------------------------------------
# Password validation
# ---------------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}
WHITENOISE_AUTOREFRESH = DEBUG
WHITENOISE_USE_FINDERS = DEBUG

# ---------------------------------------------------------------------------
# Media files
# ---------------------------------------------------------------------------
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# ---------------------------------------------------------------------------
# Default primary key field type
# ---------------------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO"),
    },
}
