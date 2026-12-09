"""Request correlation identity shared by the surfaces and the run evidence writer.

One context variable carries the identifier of the request currently being
served, so the HTTP surface, the process entry points, and the per-run evidence
records stamp the same value without threading it through every signature. A
context variable (not a global) keeps concurrent requests on one server from
overwriting each other's identifier. Unifying the record keys that the several
evidence writers emit is a separate contract task; this module only supplies
the shared identifier.
"""

from __future__ import annotations

from contextvars import ContextVar, Token
from uuid import uuid4

#: Header a caller may use to carry its own correlation identifier.
REQUEST_ID_HEADER = "X-Request-ID"

#: Environment variable an operator may use to name the run they started.
REQUEST_ID_ENV_VAR = "PSD_REQUEST_ID"

_REQUEST_ID: ContextVar[str] = ContextVar("psd_timelapse_request_id", default="")


def new_request_id() -> str:
    """Return a fresh correlation identifier."""
    return uuid4().hex


def current_request_id() -> str:
    """Return the identifier bound to this context, or an empty string."""
    return _REQUEST_ID.get()


def bind_request_id(value: str = "") -> Token[str]:
    """Bind one identifier to this context and return its reset token.

    An empty or missing value generates a fresh identifier, so a request that
    arrives without ``X-Request-ID`` is still traceable.
    """
    return _REQUEST_ID.set(value if value else new_request_id())


def reset_request_id(token: Token[str]) -> None:
    """Restore the binding captured by :func:`bind_request_id`."""
    _REQUEST_ID.reset(token)


__all__ = [
    "REQUEST_ID_ENV_VAR",
    "REQUEST_ID_HEADER",
    "bind_request_id",
    "current_request_id",
    "new_request_id",
    "reset_request_id",
]
