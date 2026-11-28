"""Request middleware for audit attribution and HQ two-factor enforcement."""

from __future__ import annotations

from contextvars import ContextVar, Token
from typing import Any

from django.conf import settings
from django.shortcuts import redirect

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


class HQTwoFactorMiddleware:
    """Require OTP verification for authenticated users in HQ mode."""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        if (
            settings.STATION_MODE == "hq"
            and request.user.is_authenticated
            and request.path_info not in {"/accounts/two-factor/", "/accounts/logout/"}
            and not request.user.is_verified()
        ):
            return redirect("accounts:two_factor")
        return self.get_response(request)
