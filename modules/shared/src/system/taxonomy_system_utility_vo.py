"""Local transport policy for the API boundary (taxonomy layer).

The API is a local transport: it binds a loopback address and it may echo raw
controller failures. Both facts are only true while the process stays local, so
one switch governs both — ``PSD_TIMELAPSE_HOSTED``. The entry point that binds
the socket and the surface that formats errors read it through these helpers so
they cannot drift apart.

No I/O and no state: each helper resolves one value from the environment it is
given (``os.environ`` by default) and returns it.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Final

# ─── Block 1: Transport constants ─────────────────────────
API_HOST_ENV_VAR: Final = "PSD_API_HOST"
API_PORT_ENV_VAR: Final = "PSD_API_PORT"
API_CORS_ORIGINS_ENV_VAR: Final = "PSD_API_CORS_ORIGINS"

#: Operator switch that says "this process is reachable beyond loopback".
HOSTED_PROFILE_ENV_VAR: Final = "PSD_TIMELAPSE_HOSTED"

DEFAULT_API_HOST: Final = "127.0.0.1"
DEFAULT_API_PORT: Final = 8000
MIN_API_PORT: Final = 1
MAX_API_PORT: Final = 65535

LOOPBACK_API_HOSTS: Final = frozenset({"127.0.0.1", "localhost", "::1", "[::1]"})

#: Addresses that mean "everyone" rather than one interface. Named here because
#: the check below is default-deny: any host that is not an explicit loopback
#: spelling, wildcards included, counts as reachable from remotely.
WILDCARD_HOSTS: Final = frozenset({"", "*", "::"})

_TRUTHY_VALUES: Final = frozenset({"1", "true", "yes", "on"})

#: Origins the local profile always trusts: loopback on any port, IPv4 and IPv6.
LOOPBACK_ORIGIN_REGEX: Final = r"https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?"


# ─── Block 2: Predicates ──────────────────────────────────
class SystemUtilityHelper:
    """Namespace class holding the stateless transport-predicate helpers."""

    @staticmethod
    def hosted_profile_enabled(
        environ: Mapping[str, str] | None = None,
    ) -> bool:
        """Return True when the operator approved serving beyond loopback."""
        source = os.environ if environ is None else environ
        return source.get(HOSTED_PROFILE_ENV_VAR, "").strip().lower() in (
            _TRUTHY_VALUES
        )


# Module-level alias so existing call sites keep working unchanged.
hosted_profile_enabled = SystemUtilityHelper.hosted_profile_enabled


__all__ = [
    "API_CORS_ORIGINS_ENV_VAR",
    "API_HOST_ENV_VAR",
    "API_PORT_ENV_VAR",
    "DEFAULT_API_HOST",
    "DEFAULT_API_PORT",
    "HOSTED_PROFILE_ENV_VAR",
    "LOOPBACK_API_HOSTS",
    "LOOPBACK_ORIGIN_REGEX",
    "MAX_API_PORT",
    "MIN_API_PORT",
    "WILDCARD_HOSTS",
    "SystemUtilityHelper",
    "hosted_profile_enabled",
]
