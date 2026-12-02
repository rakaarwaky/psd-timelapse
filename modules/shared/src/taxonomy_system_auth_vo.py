"""Authorization vocabulary for the API boundary (taxonomy layer).

Names the environment variables and HTTP headers the opt-in bearer/CSRF auth
check reads. Kept in Taxonomy because it is the shared vocabulary the utility
auth helper and the surface controllers both import; the behaviour lives in
``utility_common_auth``.

No I/O and no state: these are compile-time constants only.
"""

from __future__ import annotations

from typing import Final

#: Environment variable holding the bearer token every mutating call must send.
AUTH_TOKEN_ENV_VAR: Final = "PSD_API_AUTH_TOKEN"

#: Environment variable holding the CSRF token (optional second factor).
CSRF_TOKEN_ENV_VAR: Final = "PSD_API_CSRF_TOKEN"

#: Environment variable holding the login username (required for login).
AUTH_USERNAME_ENV_VAR: Final = "PSD_AUTH_USERNAME"

#: Environment variable holding the hashed login password (required for login).
AUTH_PASSWORD_HASH_ENV_VAR: Final = "PSD_AUTH_PASSWORD_HASH"

#: HTTP header carrying the bearer token.
AUTHORIZATION_HEADER: Final = "Authorization"

#: HTTP header carrying the CSRF token.
CSRF_HEADER: Final = "X-CSRF-Token"


class SystemAuthHelper:
    """Namespace type grouping the opt-in auth vocabulary (AES303).

    Holds no state; the constants above are the values, and this class gives
    the module a primary type so its responsibility stays discoverable.
    """


__all__ = [
    "AUTHORIZATION_HEADER",
    "AUTH_PASSWORD_HASH_ENV_VAR",
    "AUTH_TOKEN_ENV_VAR",
    "AUTH_USERNAME_ENV_VAR",
    "CSRF_HEADER",
    "CSRF_TOKEN_ENV_VAR",
    "SystemAuthHelper",
]
