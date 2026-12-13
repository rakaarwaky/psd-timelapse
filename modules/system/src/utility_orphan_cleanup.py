"""Best-effort cleanup of orphaned run folders under the XDG data dir.

An *orphan* run folder is a directory directly under ``XDGPaths.data_dir()``
whose name matches the per-PSD run-folder pattern
``<stem>-<timestamp>`` (either the legacy ``<S-M-H-d-m-Y>`` format or the new
ISO-like ``<YYYY-MM-DD_HHhMMmSSs>`` format), contains **no** ``*.mp4`` file, and
holds no evidence record of a completed render. Such folders accumulate from
failed, cancelled, or interrupted renders that never produced a final video.

The completed-render evidence check is what keeps the sweep honest: moving or
deleting the video out of a finished run folder is a normal thing to do with a
deliverable, and that must not cost the ``log/`` JSONL trail and the manifest
links with it (ANALYST BF-03). A run that recorded ``completed`` is therefore
kept — disk for finished evidence is reclaimed by the owner, not by a sweep.

The sweep never touches the ``venv`` directory or any symlink, and only removes
folders matching the run-folder pattern, so unrelated data is left untouched.
"""

import json
import logging
import re
import shutil
import time
from pathlib import Path

from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.taxonomy_xdg_paths_vo import XDGPaths
from modules.system.src.taxonomy_system_constant import VENV_SWEEP_SKIP_NAME

#: App logger held by the stdlib manager: a utility may import nothing above
#: Taxonomy, so it writes through the one logger the app logging capability
#: configures (ARCHITECTURE.md § 12).
_LOGGER = logging.getLogger(LOGGER_NAME)

# Run-folder name pattern: anything followed by either the legacy timestamp
# (%S-%M-%H-%d-%m-%Y) or the new ISO-like timestamp (%Y-%m-%d_%Hh%Mm%Ss)
# anchored at the end of the directory name.
_RUN_FOLDER_RE = re.compile(
    r"^.+-(\d{2}-\d{2}-\d{2}-\d{2}-\d{2}-\d{4}|\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s)$"
)

# Cross-process safety guard: a folder whose newest evidence log (or the folder
# itself, before logs exist) was touched within this window is considered
# recently active and never swept, so a second process cannot rmtree a
# healthy in-flight run's output, workspace, and evidence (ERR-1).
# Fixed 2× the default whole-run budget (5400 s) — OD-3.
_MIN_ORPHAN_AGE_SECONDS = 36000.0


def _looks_recently_active(path: Path) -> bool:
    """Return True when *path* shows activity within the age guard.

    The newest ``log/*.jsonl`` mtime is the freshest signal of a live run.
    Before evidence exists, the folder's own mtime stands in. An unreadable
    mtime is treated as active (fail-safe): the sweep must never rmtree a
    folder it cannot inspect.
    """
    newest: float | None = None
    log_dir = path / "log"
    if log_dir.is_dir():
        for evidence in log_dir.glob("*.jsonl"):
            try:
                mtime = evidence.stat().st_mtime
            except OSError:
                return True
            if newest is None or mtime > newest:
                newest = mtime
    if newest is None:
        try:
            newest = path.stat().st_mtime
        except OSError:
            return True
    return (time.time() - newest) < _MIN_ORPHAN_AGE_SECONDS


def is_orphan_run_dir(path: Path) -> bool:
    """Return True if *path* is an orphan run folder.

    A run folder is orphaned when it is a real directory (not a symlink), its
    name matches the run-folder timestamp pattern, it is older than the
    cross-process age guard, no ``*.mp4`` file exists anywhere inside it
    (recursive check — chosen to be safe so even a video nested in a
    subfolder marks the run as non-orphan), and its ``log/`` evidence never
    recorded a completed render.

    A folder that the age guard still considers active is not an orphan:
    another process may be writing into it right now (ERR-1).

    A folder whose contents cannot be read is reported as *not* orphaned: the
    sweep cannot prove the video is absent, so it leaves the folder alone and
    logs why instead of failing the render that asked for the sweep.
    """
    if not path.is_dir() or path.is_symlink():
        return False
    if not _RUN_FOLDER_RE.match(path.name):
        return False
    if _looks_recently_active(path):
        return False
    try:
        if any(path.rglob("*.mp4")):
            return False
        return not _records_completed_run(path / "log")
    except OSError as exc:
        _LOGGER.warning(
            "CLEANUP_FAILED: cannot inspect orphan run folder %s: %s", path, exc
        )
        return False


def _records_completed_run(log_dir: Path) -> bool:
    """Return True when one of the run's evidence files records a completion.

    Lines are screened for the status text before being parsed, so a long
    progress trail costs a substring scan rather than a JSON decode per line.
    Unreadable evidence files raise to the caller, which treats the folder as
    not provably orphaned.
    """
    completed = PipelineStage.COMPLETED.value
    marker = f'"{completed}"'
    for evidence in sorted(log_dir.glob("*.jsonl")):
        with evidence.open("r", encoding="utf-8", errors="replace") as handle:
            if _evidence_records_completed(handle, marker, completed):
                return True
    return False


def _evidence_records_completed(handle, marker: str, completed: str) -> bool:
    """Return True when any line in *handle* records a completed render."""
    for line in handle:
        if marker not in line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and record.get("status") == completed:
            return True
    return False


def prune_orphan_runs(data_dir: Path | None = None) -> int:
    """Delete orphan run folders under *data_dir* and return the count removed.

    Callers may invoke this once per sweep root (the workspace capability
    passes the XDG data dir and each configured output/workspace directory),
    so multiple roots of a single render sweep are handled by the caller, not
    by a multi-root argument here.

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
        if child.name == VENV_SWEEP_SKIP_NAME or child.is_symlink():
            continue
        if is_orphan_run_dir(child) and _remove_orphan(child):
            removed += 1
    return removed


def _remove_orphan(path: Path) -> bool:
    """Remove one orphan folder, reporting rather than hiding a failure."""
    try:
        shutil.rmtree(path)
    except OSError as exc:
        _LOGGER.error(
            "CLEANUP_FAILED: orphan run folder %s could not be removed: %s",
            path,
            exc,
        )
        return False
    return True


__all__ = ["is_orphan_run_dir", "prune_orphan_runs"]
