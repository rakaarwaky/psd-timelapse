"""Filesystem confinement for output destinations the transport may write.

The encoder deletes whatever already sits at the path it is given, so a
network-reachable surface has to decide first whether that path is one it is
allowed to overwrite. These functions answer the filesystem questions only —
where a path really resolves to, and whether that stays inside a set of
managed roots. Mapping a refusal onto an HTTP status is the caller's business.

A symlink is followed rather than trusted: the containment check runs against
the readlink-resolved path, so a link planted inside a managed directory that
points outside it is rejected instead of written through.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path
from typing import Final

#: Operator switch that lifts confinement for a local terminal session.
ALLOW_ANY_OUTPUT_ENV_VAR: Final = "PSD_TL_ALLOW_ANY_OUTPUT"


def any_output_allowed() -> bool:
    """Return True when the operator overrode output confinement."""
    return os.environ.get(ALLOW_ANY_OUTPUT_ENV_VAR, "").strip() == "1"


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
