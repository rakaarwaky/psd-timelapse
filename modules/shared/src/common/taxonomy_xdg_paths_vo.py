# PURPOSE: XDG Base Directory paths (taxonomy layer).
#
# Linux XDG standard paths for PSD Timelapse.

import os
from pathlib import Path
from datetime import datetime
from typing import Optional


# App name for XDG
APP_NAME = "psd-timelapse"


def _get_xdg_dir(env_var: str, default_subdir: str) -> Path:
    """Get XDG directory from env var or default."""
    env_value = os.environ.get(env_var)
    if env_value:
        return Path(env_value)
    return Path.home() / default_subdir


class XDGPaths:
    """XDG Base Directory paths for PSD Timelapse."""

    @staticmethod
    def config_dir() -> Path:
        """~/.config/psd-timelapse/ - Configuration files."""
        return _get_xdg_dir("XDG_CONFIG_HOME", ".config") / APP_NAME

    @staticmethod
    def data_dir() -> Path:
        """~/.local/share/psd-timelapse/ - App data (manifest)."""
        return _get_xdg_dir("XDG_DATA_HOME", ".local/share") / APP_NAME

    @staticmethod
    def videos_dir() -> Path:
        """~/Videos/psd-timelapse/ - Video output (user-visible)."""
        return _get_xdg_dir("XDG_VIDEOS_DIR", "Videos") / APP_NAME

    @staticmethod
    def cache_dir() -> Path:
        """~/.cache/psd-timelapse/ - Cache files."""
        return _get_xdg_dir("XDG_CACHE_HOME", ".cache") / APP_NAME

    @staticmethod
    def state_dir() -> Path:
        """~/.local/state/psd-timelapse/ - State files, logs."""
        return _get_xdg_dir("XDG_STATE_HOME", ".local/state") / APP_NAME

    @staticmethod
    def runtime_dir() -> Path:
        """~/.run/psd-timelapse/ - Runtime files (PID, sockets)."""
        return _get_xdg_dir("XDG_RUNTIME_DIR", ".run") / APP_NAME

    @staticmethod
    def ensure_dirs() -> None:
        """Create all XDG directories if they don't exist."""
        for dir_fn in [
            XDGPaths.config_dir,
            XDGPaths.data_dir,
            XDGPaths.videos_dir,
            XDGPaths.cache_dir,
            XDGPaths.state_dir,
        ]:
            dir_fn().mkdir(parents=True, exist_ok=True)


# Output paths
class OutputPaths:
    """Output paths following XDG standard."""

    @staticmethod
    def manifest_path(timestamp: Optional[str] = None) -> Path:
        """~/.local/share/psd-timelapse/manifest/scripting-manifest-<timestamp>.json"""
        ts = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
        return XDGPaths.data_dir() / "manifest" / f"scripting-manifest-{ts}.json"

    @staticmethod
    def video_dir() -> Path:
        """~/Videos/psd-timelapse/ - Video output directory."""
        return XDGPaths.videos_dir()

    @staticmethod
    def video_path(filename: str = "video.mp4") -> Path:
        """~/Videos/psd-timelapse/<filename>"""
        return OutputPaths.video_dir() / filename
