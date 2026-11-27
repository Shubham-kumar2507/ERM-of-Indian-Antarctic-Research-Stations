"""ASGI config for AntarcticaMS."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.station")

application = get_asgi_application()
