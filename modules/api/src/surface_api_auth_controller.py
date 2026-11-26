"""Authorization dependency for mutating API routes (surface layer).

FastAPI dependency that enforces the opt-in bearer/CSRF auth policy on the
routes that change server state or read arbitrary server files: inspect,
upload, and render. When no token is configured (the local loopback default)
the dependency is a no-op, so the developer's own machine keeps working with
zero configuration. Once a token is set, a missing or wrong credential is
answered with the standard error envelope before the handler runs.
"""

from __future__ import annotations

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
    hosted_profile_enabled,
)


def _header(request: Request, name: str) -> str:
    """Return one request header value, or "" when absent."""
    return request.headers.get(name, "")


def authorize_mutating_request(request: Request) -> None:
    """Reject a mutating call that lacks a valid token when auth is configured.

    Raises ``ApiTransportError`` (answered ``401`` for a missing/invalid bearer
    token, ``403`` for a missing/invalid CSRF token) so the caller gets the
    standard envelope. With no token configured the check returns immediately.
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
            message=_unauthorized_message("missing or invalid bearer token", request_id),
            stage=None,
        )
    if not csrf_token_valid(_header(request, CSRF_HEADER), expected_csrf):
        raise ApiTransportError(
            status_code=403,
            code=SystemErrorCode.INPUT_UNSUPPORTED.value,
            message=_unauthorized_message("missing or invalid CSRF token", request_id),
            stage=None,
        )


def _unauthorized_message(reason: str, request_id: str) -> str:
    """Return the client-facing message, hiding detail once hosted (E5)."""
    if hosted_profile_enabled():
        return f"Unauthorized {request_id or 'no-request-id'}"
    return f"Unauthorized: {reason}"


__all__ = ["authorize_mutating_request"]