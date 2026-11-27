#!/usr/bin/env python
"""Django management script for AntarcticaMS."""

import os
import sys


def main() -> None:
    """Run administrative tasks."""
    # Default to station mode; override with DJANGO_SETTINGS_MODULE env var
    default_settings = os.environ.get("STATION_MODE", "station")
    settings_map = {
        "station": "config.settings.station",
        "hq": "config.settings.hq",
    }
    settings_module = settings_map.get(default_settings, "config.settings.station")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
