"""Network policy for the API boundary (utility layer).

Stateless helpers that decide whether a host string is loopback and what
extra CORS origins the operator has configured. They are pure functions that
read from the environment and return domain values, so they belong in Utility
(AES101/AES102) and may be imported by any layer that imports Taxonomy.

They are not shared with other modules, so they live here rather than in the
feature-specific ``shared/src/system`` namespace; the constants they read stay
in Taxonomy because that is the layer that owns the import matrix, and the
utility file imports them directly.

The third helper in this file, ``hosted_profile_enabled``, is kept here too
even though it is not a network predicate: it is the same operator switch and
the same environment read, so splitting it across two files would make the
single source of truth a matter of which file a caller happened to import.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Final

# Utility may import only Taxonomy (AES201). These constants are the shared
# vocabulary; the helpers are the behaviour.
from modules.shared.src.system.taxonomy_system_utility_vo import (
    API_CORS_ORIGINS_ENV_VAR,
    HOSTED_PROFILE_ENV_VAR,
    LOOPBACK_API_HOSTS,
    WILDCARD_HOSTS,
    _TRUTHY_VALUES,
)

#: Operator switch that says "this process is reachable beyond loopback".
HOSTED_PROFILE_ENV_VAR: Final = "PSD_TIMELAPSE_HOSTED"

#: Addresses that mean "everyone" rather than one interface. Named here because
#: the check below is default-deny: any host that is not an explicit loopback
#: spelling, wildcards included, counts as reachable from remotely.
WILDCARD_HOSTS: Final = frozenset({"", "*", "::"})


def is_loopback_host(host: str) -> bool:
    """Return True when binding ``host`` keeps the API reachable locally only."""
    normalized = host.strip().lower()
    if normalized in WILDCARD_HOSTS:
        return False
    return normalized in LOOPBACK_API_HOSTS or normalized.startswith("127.")


def hosted_profile_enabled(
    environ: Mapping[str, str] | None = None,
) -> bool:
    """Return True when the operator approved serving beyond loopback."""
    source = os.environ if environ is None else environ
    return source.get(HOSTED_PROFILE_ENV_VAR, "").strip().lower() in (
        _TRUTHY_VALUES
    )


def extra_cors_origins(
    environ: Mapping[str, str] | None = None,
) -> tuple[str, ...]:
    """Return the operator-added browser origins, never a wildcard.

    ``PSD_API_CORS_ORIGINS`` is a comma-separated list for a dashboard served
    from somewhere other than loopback. A ``*`` entry is dropped: an
    unauthenticated local transport does not grant every origin just because
    one was typed, and the loopback set is already allowed by regex.
    """
    source = os.environ if environ is None else environ
    raw = source.get(API_CORS_ORIGINS_ENV_VAR, "")
    return tuple(
        origin
        for origin in (entry.strip() for entry in raw.split(","))
        if origin and origin != "*"
    )


__all__ = [
    "HOSTED_PROFILE_ENV_VAR",
    "WILDCARD_HOSTS",
    "extra_cors_origins",
    "hosted_profile_enabled",
    "is_loopback_host",
]