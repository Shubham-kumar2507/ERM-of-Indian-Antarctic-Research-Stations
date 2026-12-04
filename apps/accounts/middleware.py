"""Request middleware for audit attribution."""

from __future__ import annotations

from contextvars import ContextVar, Token
from typing import Any

_current_actor: ContextVar[Any | None] = ContextVar("audit_actor", default=None)


def get_current_actor() -> Any | None:
    """Return the authenticated user associated with the current request."""
    return _current_actor.get()


class AuditActorMiddleware:
    """Make the current request user available to model audit signals."""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        actor = request.user if request.user.is_authenticated else None
        token: Token[Any | None] = _current_actor.set(actor)
        try:
            return self.get_response(request)
        finally:
            _current_actor.reset(token)
