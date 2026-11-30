"""Run Django management commands using environment variables pulled from Vercel."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
load_dotenv(BASE_DIR / ".env.local")

os.environ["VERCEL"] = "1"
os.environ["STATION_MODE"] = "hq"
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.hq"
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

from django.core.management import execute_from_command_line  # noqa: E402

commands = sys.argv[1:] or ["migrate", "--noinput"]
execute_from_command_line(["manage.py", *commands])
