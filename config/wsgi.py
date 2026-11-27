"""WSGI config for AntarcticaMS."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.station")

application = get_wsgi_application()
