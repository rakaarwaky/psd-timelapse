"""Filesystem provisioning for the XDG base directories (utility layer).

Taxonomy answers *where* the app's files live; this module performs the I/O of
creating them, so ``taxonomy_xdg_paths_vo.py`` stays free of side effects and
the domain foundation never touches the disk (merged-plan X-A1 / AES401).

Only the root layer and the layers above it may call this: a utility cannot
import a utility (AES201), so anything below must keep receiving the paths it
is handed rather than provisioning directories itself.
"""

import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from modules.shared.src.common.taxonomy_xdg_paths_vo import (
    MANIFEST_TIMESTAMP_FORMAT,
    XDGPaths,
)

# The Base Directory spec requires private directories for user data and runtime files.
BASE_DIR_MODE = 0o700
RUNTIME_DIR_MODE = 0o700


def manifest_timestamp() -> str:
    """Return the current UTC time in ``MANIFEST_TIMESTAMP_FORMAT``.

    Read of the clock plus a format, so it belongs with the filesystem side
    effects rather than in the path vocabulary: no ``taxonomy_*`` file carries
    behaviour (merged-plan X-A1 / AES401).
    """
    return datetime.now(UTC).strftime(MANIFEST_TIMESTAMP_FORMAT)


def ensure_base_dirs() -> None:
    """Create the four XDG base directories (config, data, cache, state) with mode 0700.

    The runtime directory is intentionally excluded: it has no fallback and
    must only be created through :func:`ensure_runtime_dir`, and only when the
    environment provides ``XDG_RUNTIME_DIR``.
    """
    dir_fns: tuple[Callable[[], Path], ...] = (
        XDGPaths.config_dir,
        XDGPaths.data_dir,
        XDGPaths.cache_dir,
        XDGPaths.state_dir,
    )
    for dir_fn in dir_fns:
        path = dir_fn()
        path.mkdir(mode=BASE_DIR_MODE, parents=True, exist_ok=True)
        try:
            os.chmod(path, BASE_DIR_MODE)
        except OSError:
            pass


def ensure_runtime_dir() -> Path | None:
    """Create and return :meth:`XDGPaths.runtime_dir` with mode 0700, or None.

    ``mkdir``'s mode is ignored for a pre-existing directory, so the
    permission is enforced with an explicit chmod that tightens any inherited
    group or world access. Nothing is created under ``$HOME`` when the
    variable is unset, empty or relative.
    """
    runtime = XDGPaths.runtime_dir()
    if runtime is None:
        return None
    runtime.mkdir(mode=RUNTIME_DIR_MODE, parents=True, exist_ok=True)
    os.chmod(runtime, RUNTIME_DIR_MODE)
    return runtime


__all__ = [
    "BASE_DIR_MODE",
    "RUNTIME_DIR_MODE",
    "ensure_base_dirs",
    "ensure_runtime_dir",
    "manifest_timestamp",
]
