"""Filesystem confinement for output destinations the transport may write.

The encoder deletes whatever already sits at the path it is given, so a
network-reachable surface has to decide first whether that path is one it is
allowed to overwrite. These functions answer the filesystem questions only —
where a path really resolves to, and whether that stays inside a set of
managed roots. Mapping a refusal onto an HTTP status is the caller's business.

A symlink is followed rather than trusted: the containment check runs against
the readlink-resolved path, so a link planted inside a managed directory that
points outside it is rejected instead of written through.

The operator override is evaluated here, at the single choke point, so no
transport can drift back to trusting it blindly: it is ignored under the
hosted profile and every effective lift is audit-logged.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterable
from pathlib import Path
from typing import Final

from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.system.taxonomy_system_utility_vo import (
    HOSTED_PROFILE_ENV_VAR,
    hosted_profile_enabled,
)

#: Operator switch that lifts confinement for a local terminal session.
ALLOW_ANY_OUTPUT_ENV_VAR: Final = "PSD_TL_ALLOW_ANY_OUTPUT"

#: Process-wide app logger, held and configured by the stdlib manager: a utility
#: may import nothing above Taxonomy, so the rotating file is written through the
#: one logger object the app logging capability owns (ARCHITECTURE.md § 12).
_LOGGER = logging.getLogger(LOGGER_NAME)


def any_output_allowed() -> bool:
    """Return True when the operator overrode output confinement.

    The override is a local-terminal escape hatch only: under
    ``PSD_TIMELAPSE_HOSTED=1`` it is ignored, because a transport reachable
    beyond loopback has no operator standing in front of it to grant it (D2).
    Every effective lift writes one audit line to the application log, and an
    attempted lift under the hosted profile writes one too.
    """
    if os.environ.get(ALLOW_ANY_OUTPUT_ENV_VAR, "").strip() != "1":
        return False
    if hosted_profile_enabled():
        _LOGGER.warning(
            "audit: %s ignored under %s=1; output confinement stays on",
            ALLOW_ANY_OUTPUT_ENV_VAR,
            HOSTED_PROFILE_ENV_VAR,
        )
        return False
    _LOGGER.warning(
        "audit: output confinement lifted for this request by %s=1",
        ALLOW_ANY_OUTPUT_ENV_VAR,
    )
    return True


def resolve_for_write(candidate: Path) -> Path:
    """Return ``candidate`` with every symlink resolved, even if it is new.

    ``Path.resolve()`` on a missing leaf already keeps the last component
    literal; the parent is resolved separately so a directory symlink cannot
    hide behind a name that does not exist yet.
    """
    resolved = candidate.resolve()
    if resolved.exists():
        return resolved
    parent = resolved.parent
    return (parent if parent.exists() else parent.resolve()) / resolved.name


def under_managed_root(resolved: Path, roots: Iterable[Path]) -> Path | None:
    """Return the first managed root that contains ``resolved``, or None.

    Each root is readlink-resolved too, because a managed directory reached
    through a symlink still describes the same tree.
    """
    for root in roots:
        try:
            anchor = Path(os.path.realpath(root))
            resolved.relative_to(anchor)
        except (OSError, ValueError):
            continue
        return anchor
    return None


__all__ = [
    "ALLOW_ANY_OUTPUT_ENV_VAR",
    "any_output_allowed",
    "resolve_for_write",
    "under_managed_root",
]
