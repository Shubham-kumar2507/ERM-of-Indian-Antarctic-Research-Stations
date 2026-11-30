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
        self, *, omit: str = ""
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        for key in (
            "VERCEL",
            "DJANGO_SETTINGS_MODULE",
            "STATION_MODE",
            "DJANGO_SECRET_KEY",
            "FIELD_ENCRYPTION_KEY",
            "DATABASE_URL",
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
                "DATABASE_URL": (
                    "postgresql://test:test@db.example.test:5432/antarctica"
                    "?sslmode=require"
                ),
                "REDIS_URL": "rediss://default:token@redis.example.test:6379",
                "VERCEL_URL": "antarcticams-test.vercel.app",
            }
        )
        if omit:
            env.pop(omit, None)
        return subprocess.run(
            [
                sys.executable,
                "-c",
                (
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
                ),
            ],
            cwd=BASE_DIR,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_vercel_uses_serverless_safe_hq_and_postgresql_settings(self) -> None:
        result = self.run_vercel_settings()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_vercel_fails_fast_if_required_configuration_is_missing(self) -> None:
        for required_variable in (
            "DJANGO_SECRET_KEY",
            "FIELD_ENCRYPTION_KEY",
            "DATABASE_URL",
            "REDIS_URL",
        ):
            with self.subTest(required_variable=required_variable):
                result = self.run_vercel_settings(omit=required_variable)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(
                    f"{required_variable} must be configured",
                    result.stderr,
                )
