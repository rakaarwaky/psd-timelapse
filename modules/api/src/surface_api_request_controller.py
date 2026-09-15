"""Request correlation for the local PSD Timelapse API surface.

Binds the shared request identifier for the lifetime of one HTTP call so the app
log, the per-run evidence writer, and a hosted error envelope all carry the same
value (O-01). The identifier comes from ``X-Request-ID`` when the caller sent
one, otherwise it is generated; either way it is echoed back on the response so
a client can quote it.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from modules.shared.src.common.utility_common_request_context import (
    REQUEST_ID_HEADER,
    bind_request_id,
    current_request_id,
    reset_request_id,
)


class RequestController:
    """Pure ASGI middleware that owns one request's correlation identifier."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        """Bind the identifier, then hand the call to the wrapped app."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        token = bind_request_id(_incoming_request_id(scope))
        try:
            await self._app(scope, receive, _stamp(current_request_id(), send))
        finally:
            reset_request_id(token)


def _incoming_request_id(scope: Scope) -> str:
    """Return the caller-supplied identifier, if the request carried one."""
    for raw_name, raw_value in scope.get("headers", []):
        if raw_name.decode("latin-1").lower() == REQUEST_ID_HEADER.lower():
            return raw_value.decode("latin-1").strip()
    return ""


def _stamp(request_id: str, send: Send) -> Callable[[Message], Awaitable[None]]:
    """Return a ``send`` callable that adds the identifier header once."""

    async def _send(message: Message) -> None:
        if message["type"] == "http.response.start" and request_id:
            MutableHeaders(scope=message).append(REQUEST_ID_HEADER, request_id)
        await send(message)

    return _send


__all__ = ["RequestController"]
