"""Best-effort cleanup of orphaned run folders under the XDG data dir.

An *orphan* run folder is a directory directly under ``XDGPaths.data_dir()``
whose name matches the per-PSD run-folder pattern
``<stem>-<timestamp>`` (either the legacy ``<S-M-H-d-m-Y>`` format or the new
ISO-like ``<YYYY-MM-DD_HHhMMmSSs>`` format) and which contains **no**
``*.mp4`` file. These accumulate from failed, cancelled, or interrupted renders
that never produced a final video.

The sweep never touches the ``venv`` directory or any symlink, and only removes
folders matching the run-folder pattern, so unrelated data is left untouched.
"""

import re
import shutil
from pathlib import Path

from modules.shared.src.common.taxonomy_logging_utility_vo import get_logger
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

# Run-folder name pattern: anything followed by either the legacy timestamp
# (%S-%M-%H-%d-%m-%Y) or the new ISO-like timestamp (%Y-%m-%d_%Hh%Mm%Ss)
# anchored at the end of the directory name.
_RUN_FOLDER_RE = re.compile(
    r"^.+-(\d{2}-\d{2}-\d{2}-\d{2}-\d{2}-\d{4}|\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s)$"
)


def is_orphan_run_dir(path: Path) -> bool:
    """Return True if *path* is an orphan run folder.

    A run folder is orphaned when it is a real directory (not a symlink),
    its name matches the run-folder timestamp pattern, and no ``*.mp4`` file
    exists anywhere inside it (recursive check — chosen to be safe so even a
    video nested in a subfolder marks the run as non-orphan).

    A folder whose contents cannot be read is reported as *not* orphaned: the
    sweep cannot prove the video is absent, so it leaves the folder alone and
    logs why instead of failing the render that asked for the sweep.
    """
    if not path.is_dir() or path.is_symlink():
        return False
    if not _RUN_FOLDER_RE.match(path.name):
        return False
    try:
        has_video = any(path.rglob("*.mp4"))
    except OSError as exc:
        get_logger().warning(
            "CLEANUP_FAILED: cannot inspect orphan run folder %s: %s", path, exc
        )
        return False
    return not has_video


def prune_orphan_runs(data_dir: Path | None = None) -> int:
    """Delete orphan run folders under *data_dir* and return the count removed.

    Removal is best-effort but never silent: a folder that survives the sweep
    is reported to the app log with the ``CLEANUP_FAILED`` identifier the System
    error contract uses for the same class of failure, so leftover disk usage is
    visible to whoever looks (BF-4). It still matches the run-folder pattern, so
    the next sweep retries it.

    The ``venv`` directory and any symlinks are always skipped, and only folders
    matching the run-folder pattern are considered.

    If *data_dir* is ``None`` the XDG data directory is used. A missing data
    directory yields ``0`` with no error.
    """
    root = Path(data_dir) if data_dir is not None else XDGPaths.data_dir()
    if not root.is_dir():
        return 0
    removed = 0
    for child in root.iterdir():
        if child.name == "venv" or child.is_symlink():
            continue
        if is_orphan_run_dir(child) and _remove_orphan(child):
            removed += 1
    return removed


def _remove_orphan(path: Path) -> bool:
    """Remove one orphan folder, reporting rather than hiding a failure."""
    try:
        shutil.rmtree(path)
    except OSError as exc:
        get_logger().error(
            "CLEANUP_FAILED: orphan run folder %s could not be removed: %s",
            path,
            exc,
        )
        return False
    return True


__all__ = ["is_orphan_run_dir", "prune_orphan_runs"]
