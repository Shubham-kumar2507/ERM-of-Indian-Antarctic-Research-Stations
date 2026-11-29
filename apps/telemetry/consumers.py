"""Django Channels WebSocket consumer for real-time telemetry push."""

from __future__ import annotations

try:
    from channels.generic.websocket import AsyncJsonWebsocketConsumer
except ImportError:  # pragma: no cover - graceful fallback when channels is absent

    class AsyncJsonWebsocketConsumer:  # type: ignore[no-redef]
        """Minimal stub when Django Channels is not installed."""

        async def accept(self) -> None:
            pass

        async def send_json(self, content: dict) -> None:
            pass


class TelemetryConsumer(AsyncJsonWebsocketConsumer):
    """Push sensor updates and alerts to connected dashboard clients."""

    async def connect(self) -> None:
        self.station_code = self.scope["url_route"]["kwargs"]["station_code"]
        self.group_name = f"telemetry_{self.station_code}"
        if hasattr(self, "channel_layer") and self.channel_layer is not None:
            await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code: int) -> None:
        if hasattr(self, "channel_layer") and self.channel_layer is not None:
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def sensor_update(self, event: dict) -> None:
        """Handle sensor_update messages from the channel layer."""
        await self.send_json(event["data"])

    async def alert_update(self, event: dict) -> None:
        """Handle new alert notifications."""
        await self.send_json({"type": "alert", **event["data"]})
