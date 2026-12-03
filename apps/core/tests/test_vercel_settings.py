"""Tests for Vercel-specific Django configuration."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parents[3]


class VercelSettingsTests(SimpleTestCase):
    def run_vercel_settings(
        self,
        *,
        omit: str = "",
        database_variable: str = "POSTGRES_URL",
        with_redis: bool = False,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        for key in (
            "VERCEL",
            "DJANGO_SETTINGS_MODULE",
            "STATION_MODE",
            "DJANGO_SECRET_KEY",
            "FIELD_ENCRYPTION_KEY",
            "POSTGRES_URL",
            "DATABASE_URL",
            "POSTGRES_URL_NON_POOLING",
            "DATABASE_URL_UNPOOLED",
            "REDIS_URL",
            "VERCEL_URL",
            "DJANGO_ALLOWED_HOSTS",
            "DJANGO_CSRF_TRUSTED_ORIGINS",
        ):
            env.pop(key, None)
        env.update(
            {
                "VERCEL": "1",
                "DJANGO_SETTINGS_MODULE": "config.settings.hq",
                "STATION_MODE": "hq",
                "DJANGO_SECRET_KEY": "test-deployment-secret",
                "FIELD_ENCRYPTION_KEY": "test-field-encryption-secret",
                "VERCEL_URL": "antarcticams-test.vercel.app",
            }
        )
        env[database_variable] = (
            "postgresql://test:test@db.example.test:5432/antarctica"
            "?sslmode=require"
        )
        if with_redis:
            env["REDIS_URL"] = "rediss://default:token@redis.example.test:6379"
        if omit:
            env.pop(omit, None)
        assertions = (
            "import django; django.setup(); "
            "from django.conf import settings; "
            "assert settings.STATION_MODE == 'hq'; "
            "assert settings.DATABASES['default']['ENGINE'] "
            "== 'django.db.backends.postgresql'; "
            "assert settings.DATABASES['default']['HOST'] "
            "== 'db.example.test'; "
            "assert settings.DATABASES['default']['OPTIONS'] "
            "['sslmode'] == 'require'; "
            "assert settings.DATABASES['default']['CONN_MAX_AGE'] == 0; "
            "assert 'django.contrib.gis' not in settings.INSTALLED_APPS; "
            "assert settings.ALLOWED_HOSTS == "
            "['antarcticams-test.vercel.app']; "
            "assert settings.SESSION_COOKIE_SECURE"
        )
        if with_redis:
            assertions += (
                "; assert settings.CACHES['default']['BACKEND'] "
                "== 'django.core.cache.backends.redis.RedisCache'; "
                "assert settings.CHANNEL_LAYERS['default']['BACKEND'] "
                "== 'channels_redis.core.RedisChannelLayer'"
            )
        else:
            assertions += (
                "; assert settings.REDIS_URL is None; "
                "assert settings.CACHES['default']['BACKEND'] "
                "== 'django.core.cache.backends.locmem.LocMemCache'; "
                "assert settings.CHANNEL_LAYERS['default']['BACKEND'] "
                "== 'channels.layers.InMemoryChannelLayer'; "
                "assert settings.CELERY_BROKER_URL == 'memory://'; "
                "assert settings.CELERY_RESULT_BACKEND == 'cache+memory://'"
            )
        return subprocess.run(
            [
                sys.executable,
                "-c",
                assertions,
            ],
            cwd=BASE_DIR,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_vercel_uses_pooled_postgres_without_redis(self) -> None:
        result = self.run_vercel_settings()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_vercel_accepts_database_url_alias(self) -> None:
        result = self.run_vercel_settings(database_variable="DATABASE_URL")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_vercel_uses_redis_when_configured(self) -> None:
        result = self.run_vercel_settings(with_redis=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_vercel_fails_fast_if_required_configuration_is_missing(self) -> None:
        for required_variable in (
            "DJANGO_SECRET_KEY",
            "FIELD_ENCRYPTION_KEY",
            "POSTGRES_URL",
        ):
            with self.subTest(required_variable=required_variable):
                result = self.run_vercel_settings(omit=required_variable)
                self.assertNotEqual(result.returncode, 0)
                expected_message = (
                    "A PostgreSQL URL must be configured"
                    if required_variable == "POSTGRES_URL"
                    else f"{required_variable} must be configured"
                )
                self.assertIn(expected_message, result.stderr)
