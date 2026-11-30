"""ASGI config for AntarcticaMS supporting HTTP and Django Channels WebSockets."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    (
        "config.settings.hq"
        if os.environ.get("VERCEL") == "1"
        else "config.settings.station"
    ),
)

django_asgi_app = get_asgi_application()

try:
    from channels.auth import AuthMiddlewareStack
    from channels.routing import ProtocolTypeRouter, URLRouter
    from django.urls import re_path

    from apps.telemetry.consumers import TelemetryConsumer

    application = ProtocolTypeRouter(
        {
            "http": django_asgi_app,
            "websocket": AuthMiddlewareStack(
                URLRouter(
                    [
                        re_path(
                            r"ws/telemetry/(?P<station_code>\w+)/$",
                            TelemetryConsumer.as_asgi(),
                        ),
                    ]
                )
            ),
        }
    )
except ImportError:  # pragma: no cover - fallback when channels is absent
    application = django_asgi_app
