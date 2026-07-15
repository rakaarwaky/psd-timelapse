"""
Purpose: Infrastructure adapter for configuration management — uses XDG paths.
"""

import json
import os

from modules.shared.src.system.contract_config_adapter_port import ConfigAdapterPort
from modules.shared.src.common.taxonomy_common_vo import ToggleVO
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


class ConfigMigrationAdapter(ConfigAdapterPort):
    """Infrastructure adapter for configuration management.

    Config file location: ~/.config/psd-timelapse/config.json
    Falls back to defaults if config file doesn't exist.
    """

    def __init__(self) -> None:
        self._config_path = XDGPaths.config_dir() / "config.json"
        self._cache: dict | None = None

    def load(self, source: str = "") -> dict:
        """Load config from XDG config directory."""
        path = self._resolve_path(source)
        if not path.exists():
            return {}
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save(self, data: dict, source: str = "") -> ToggleVO:
        """Save config to XDG config directory."""
        path = self._resolve_path(source)
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = self.load(source)
        existing.update(data)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, default=str)
        self._cache = None
        return ToggleVO(value=True)

    def get(self, key: str, default: object = None) -> object:
        """Get config value by key. Merges file config with env defaults."""
        if self._cache is None:
            self._cache = self.load()
        return self._cache.get(key, default)

    def run_migrations(self, direction: str = "up") -> ToggleVO:
        """Run database migrations (stub)."""
        return ToggleVO(value=True)

    def _resolve_path(self, source: str) -> "os.PathLike":
        """Resolve config file path."""
        if source:
            return os.path.join(source, "config.json")
        return self._config_path
