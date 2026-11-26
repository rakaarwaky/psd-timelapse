"""Authorization dependency for mutating API routes (surface layer).

FastAPI dependency that enforces the opt-in bearer/CSRF auth policy on the
routes that change server state or read arbitrary server files: inspect,
upload, and render. When no token is configured (the local loopback default)
the dependency is a no-op, so the developer's own machine keeps working with
zero configuration. Once a token is set, a missing or wrong credential is
answered with the standard error envelope before the handler runs.

A second line of defence is the Origin/Referer check: when auth is enabled,
a mutating call carrying an ``Origin`` (or ``Referer``) header must come
from a loopback origin. This rejects a cross-origin caller even when it has
the token, because a same-origin browser attacker cannot forge the token
from an ``Origin`` the server did not mint. The loopback regex mirrors the
CORS policy in ``surface_api_controller`` so the two agree on which origins
are local.
"""

from __future__ import annotations

import re

from fastapi import Request

from modules.api.src.surface_api_response_view import ApiTransportError
from modules.shared.src.common.utility_common_auth import (
    bearer_token_valid,
    configured_auth_token,
    configured_csrf_token,
    csrf_token_valid,
)
from modules.shared.src.common.utility_common_request_context import (
    current_request_id,
)
from modules.shared.src.system.taxonomy_system_auth_vo import (
    AUTHORIZATION_HEADER,
    CSRF_HEADER,
)
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode
from modules.shared.src.system.taxonomy_system_utility_vo import (
    LOOPBACK_ORIGIN_REGEX,
    hosted_profile_enabled,
)

#: Compiled once at import; the pattern mirrors the CORS loopback policy so
#: the origin check and the CORS allow-list agree on which origins are local.
_LOOPBACK_ORIGIN = re.compile(LOOPBACK_ORIGIN_REGEX)


def _header(request: Request, name: str) -> str:
    """Return one request header value, or "" when absent."""
    return request.headers.get(name, "")


def _loopback_origin_ok(request: Request) -> bool:
    """Return True when the request's Origin/Referer is loopback or absent.

    A mutating call that carries no Origin or Referer header is a CLI or
    script caller, not a browser cross-site forgery, so it passes. When
    either header is present it must match the loopback origin regex; a
    cross-origin Origin (``https://evil.example``) is the classic CSRF
    signal, and the token alone must not be enough for that caller.
    """
    origin = _header(request, "Origin")
    if not origin:
        # Fall back to Referer when Origin is absent: a form-based attacker
        # may only send Referer.
        referer = _header(request, "Referer")
        if not referer:
            return True
        origin = referer
    return bool(_LOOPBACK_ORIGIN.fullmatch(origin))


def authorize_mutating_request(request: Request) -> None:
    """Reject a mutating call that lacks a valid token when auth is configured.

    Raises ``ApiTransportError`` (answered ``401`` for a missing/invalid bearer
    token, ``403`` for a missing/invalid CSRF token, and ``403`` for a
    cross-origin Origin/Referer) so the caller gets the standard envelope.
    With no token configured the check returns immediately, leaving the
    local loopback profile unchanged.
    """
    expected_token = configured_auth_token()
    expected_csrf = configured_csrf_token()
    if not expected_token and not expected_csrf:
        return
    request_id = current_request_id()
    if not bearer_token_valid(_header(request, AUTHORIZATION_HEADER), expected_token):
        raise ApiTransportError(
            status_code=401,
            code=SystemErrorCode.INPUT_UNSUPPORTED.value,
            message=_unauthorized_message(
                "missing or invalid bearer token", request_id
            ),
            stage=None,
        )
    if not csrf_token_valid(_header(request, CSRF_HEADER), expected_csrf):
        raise ApiTransportError(
            status_code=403,
            code=SystemErrorCode.INPUT_UNSUPPORTED.value,
            message=_unauthorized_message("missing or invalid CSRF token", request_id),
            stage=None,
        )
    # Once the credential is valid, refuse a cross-origin caller outright:
    # a token that leaked into a browser is still useless from an origin the
    # server did not mint. Checked only when auth is enabled so the local
    # profile is untouched.
    if not _loopback_origin_ok(request):
        raise ApiTransportError(
            status_code=403,
            code=SystemErrorCode.INPUT_UNSUPPORTED.value,
            message=_unauthorized_message("cross-origin request rejected", request_id),
            stage=None,
        )


def _unauthorized_message(reason: str, request_id: str) -> str:
    """Return the client-facing message, hiding detail once hosted (E5)."""
    if hosted_profile_enabled():
        return f"Unauthorized {request_id or 'no-request-id'}"
    return f"Unauthorized: {reason}"


__all__ = ["authorize_mutating_request"]
