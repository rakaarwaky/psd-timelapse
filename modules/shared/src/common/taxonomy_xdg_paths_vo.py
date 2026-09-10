"""XDG Base Directory paths (taxonomy layer).

Linux XDG standard paths for PSD Timelapse. This module is the SINGLE
source of truth for filesystem locations: no other module may re-implement
XDG env-var fallbacks.

Spec notes (https://specifications.freedesktop.org/basedir-spec/latest/):
- config/data/cache/state have $HOME-relative fallbacks.
- XDG_RUNTIME_DIR has NO fallback: when unset, runtime files are skipped.
- XDG_VIDEOS_DIR is NOT a Base Directory variable and is never read;
  rendered MP4s default to the per-PSD run dir under data_dir().
"""

import os
from datetime import UTC, datetime
from pathlib import Path

from modules.shared.src.common.taxonomy_common_constant import APP_NAME

# Run-folder timestamp format (ISO-like readable): 2026-08-29_10h51m06s
RUN_FOLDER_TIMESTAMP_FORMAT = "%Y-%m-%d_%Hh%Mm%Ss"

# Legacy manifest filename timestamp format: 20260712_123456
MANIFEST_TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"


def _get_xdg_dir(env_var: str, default_subdir: str) -> Path:
    """Get XDG directory from env var or default.

    Per the spec, values must be absolute; a relative value is invalid
    and ignored, falling back to the documented $HOME-relative default.
    """
    env_value = os.environ.get(env_var)
    if env_value:
        path = Path(env_value)
        if path.is_absolute():
            return path
    return Path.home() / default_subdir


def manifest_timestamp() -> str:
    """Return the current UTC time in MANIFEST_TIMESTAMP_FORMAT."""
    return datetime.now(UTC).strftime(MANIFEST_TIMESTAMP_FORMAT)


# XDG Paths
class XDGPaths:
    """Linux XDG Base Directory specification paths."""

    @staticmethod
    def config_dir() -> Path:
        """~/.config/psd-timelapse/ - Configuration files."""
        return _get_xdg_dir("XDG_CONFIG_HOME", ".config") / APP_NAME

    @staticmethod
    def data_dir() -> Path:
        """~/.local/share/psd-timelapse/ - User data (manifests, outputs)."""
        return _get_xdg_dir("XDG_DATA_HOME", ".local/share") / APP_NAME

    @staticmethod
    def venv_dir() -> Path:
        """~/.local/share/psd-timelapse/venv/ - Isolated Python virtual environment."""
        return XDGPaths.data_dir() / "venv"

    @staticmethod
    def manifest_dir() -> Path:
        """<data_dir>/manifest/ - Manifests for renders without a PSD stem."""
        return XDGPaths.data_dir() / "manifest"

    @staticmethod
    def cache_dir() -> Path:
        """~/.cache/psd-timelapse/ - Temporary rendered frames, intermediate files."""
        return _get_xdg_dir("XDG_CACHE_HOME", ".cache") / APP_NAME

    @staticmethod
    def state_dir() -> Path:
        """~/.local/state/psd-timelapse/ - Logs, history."""
        return _get_xdg_dir("XDG_STATE_HOME", ".local/state") / APP_NAME

    @staticmethod
    def runtime_dir() -> Path | None:
        """$XDG_RUNTIME_DIR/psd-timelapse/ - Sockets, PID files.

        Per the Base Directory spec, XDG_RUNTIME_DIR has NO fallback:
        returns None when the variable is unset, empty, or relative
        (invalid), and callers must skip runtime files instead of
        writing under $HOME.
        """
        env_value = os.environ.get("XDG_RUNTIME_DIR")
        if not env_value:
            return None
        path = Path(env_value)
        if not path.is_absolute():
            return None
        return path / APP_NAME

    @staticmethod
    def ensure_runtime_dir() -> Path | None:
        """Create and return runtime_dir() with mode 0700, or None if unset.

        The XDG spec requires the runtime directory to be private (0700);
        it is never created under $HOME as a fallback. mkdir's mode is
        ignored for pre-existing directories, so the permission is enforced
        with an explicit chmod to tighten any inherited group/world access.
        """
        runtime = XDGPaths.runtime_dir()
        if runtime is None:
            return None
        runtime.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(runtime, 0o700)
        return runtime

    @staticmethod
    def psd_output_dir(psd_stem: str, timestamp: str | None = None) -> Path:
        """<data_dir>/<psd-stem>-<timestamp>/ - Per-PSD output root.

        Layout: manifest/ (scripting + animator JSON), log/ (<run-id>.jsonl),
        and the rendered <psd-stem>.mp4 at the folder root.
        """
        ts = timestamp or datetime.now(UTC).astimezone().strftime(
            RUN_FOLDER_TIMESTAMP_FORMAT
        )
        return XDGPaths.data_dir() / f"{psd_stem}-{ts}"

    @staticmethod
    def ensure_dirs() -> None:
        """Create the four XDG base directories (config, data, cache, state).

        The runtime directory is intentionally excluded: it has no fallback
        and must only be created via ensure_runtime_dir() when the
        environment provides XDG_RUNTIME_DIR.
        """
        for dir_fn in [
            XDGPaths.config_dir,
            XDGPaths.data_dir,
            XDGPaths.cache_dir,
            XDGPaths.state_dir,
        ]:
            dir_fn().mkdir(parents=True, exist_ok=True)


__all__ = [
    "APP_NAME",
    "MANIFEST_TIMESTAMP_FORMAT",
    "RUN_FOLDER_TIMESTAMP_FORMAT",
    "XDGPaths",
    "manifest_timestamp",
]
