"""XDG Base Directory paths (taxonomy layer).

Linux XDG standard paths for PSD Timelapse.
"""

import os
from datetime import UTC, datetime
from pathlib import Path

from modules.shared.src.common.taxonomy_common_constant import APP_NAME

# Run-folder timestamp format (ISO-like readable): 2026-08-29_10h51m06s
RUN_FOLDER_TIMESTAMP_FORMAT = "%Y-%m-%d_%Hh%Mm%Ss"


def _get_xdg_dir(env_var: str, default_subdir: str) -> Path:
    """Get XDG directory from env var or default."""
    env_value = os.environ.get(env_var)
    if env_value:
        return Path(env_value)
    return Path.home() / default_subdir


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
    def cache_dir() -> Path:
        """~/.cache/psd-timelapse/ - Temporary rendered frames, intermediate files."""
        return _get_xdg_dir("XDG_CACHE_HOME", ".cache") / APP_NAME

    @staticmethod
    def state_dir() -> Path:
        """~/.local/state/psd-timelapse/ - Logs, history."""
        return _get_xdg_dir("XDG_STATE_HOME", ".local/state") / APP_NAME

    @staticmethod
    def runtime_dir() -> Path:
        """$XDG_RUNTIME_DIR/psd-timelapse/ - Sockets, PID files."""
        return _get_xdg_dir("XDG_RUNTIME_DIR", ".local/run") / APP_NAME

    @staticmethod
    def videos_dir() -> Path:
        """~/Videos/psd-timelapse/ - Default output directory for rendered MP4s."""
        return _get_xdg_dir("XDG_VIDEOS_DIR", "Videos") / APP_NAME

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
        """Create all required XDG directories."""
        for dir_fn in [
            XDGPaths.config_dir,
            XDGPaths.data_dir,
            XDGPaths.cache_dir,
            XDGPaths.state_dir,
            XDGPaths.videos_dir,
        ]:
            dir_fn().mkdir(parents=True, exist_ok=True)


__all__ = [
    "APP_NAME",
    "RUN_FOLDER_TIMESTAMP_FORMAT",
    "XDGPaths",
]