"""Opt-in bearer/CSRF authorization for mutating API calls (utility layer).

The local profile binds loopback and trusts every caller, so these checks are
inert until the operator configures a token. Once ``PSD_API_AUTH_TOKEN`` (and
optionally ``PSD_API_CSRF_TOKEN``) is set, every mutating route — inspect,
upload, render — must present the matching ``Authorization: Bearer <token>``
header, and, when a CSRF token is configured, the matching ``X-CSRF-Token``
header. A missing or wrong value is answered ``401``/``403`` before any work.

Stateless and environment-driven: each call reads the configured secret and
compares it in constant time. A utility may import only Taxonomy (AES201), so
the env-var names live in Taxonomy and are imported here.
"""

from __future__ import annotations

import hmac
import os

from modules.shared.src.system.taxonomy_system_auth_vo import (
    AUTH_TOKEN_ENV_VAR,
    CSRF_TOKEN_ENV_VAR,
)

#: Header carrying the bearer token on the request.
BEARER_PREFIX = "Bearer "


def _configured(name: str) -> str:
    """Return the trimmed operator-configured secret, or "" when unset."""
    return os.environ.get(name, "").strip()


def _constant_time_equals(expected: str, provided: str) -> bool:
    """Compare two secrets without leaking length or content through timing."""
    return hmac.compare_digest(expected.encode("utf-8"), provided.encode("utf-8"))


def bearer_token_valid(authorization_header: str, expected_token: str) -> bool:
    """Return True when the Authorization header carries the expected token."""
    if not expected_token:
        return True
    if not authorization_header.startswith(BEARER_PREFIX):
        return False
    provided = authorization_header[len(BEARER_PREFIX):].strip()
    return bool(provided) and _constant_time_equals(expected_token, provided)


def csrf_token_valid(csrf_header: str, expected_csrf: str) -> bool:
    """Return True when the CSRF header carries the expected token."""
    if not expected_csrf:
        return True
    return bool(csrf_header) and _constant_time_equals(expected_csrf, csrf_header.strip())


def configured_auth_token() -> str:
    """Return the configured bearer token, or "" when auth is off."""
    return _configured(AUTH_TOKEN_ENV_VAR)


def configured_csrf_token() -> str:
    """Return the configured CSRF token, or "" when CSRF is off."""
    return _configured(CSRF_TOKEN_ENV_VAR)


def has_parent_traversal(raw_path: str) -> bool:
    """Return True when a path carries a ``..`` segment that climbs a level.

    A server-side inspect reads whatever local file the caller names, so a
    ``..`` segment is the classic way to walk out of an intended directory.
    Absolute paths without ``..`` (a tmp file, a repo fixture) stay valid;
    only an explicit parent reference is refused. ``.`` segments are harmless
    and ignored.
    """
    normalized = raw_path.replace("\\", "/")
    return any(segment == ".." for segment in normalized.split("/"))


__all__ = [
    "BEARER_PREFIX",
    "bearer_token_valid",
    "configured_auth_token",
    "configured_csrf_token",
    "csrf_token_valid",
    "has_parent_traversal",
]