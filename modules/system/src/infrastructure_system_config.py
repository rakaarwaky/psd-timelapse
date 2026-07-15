"""Infrastructure adapter for configuration management."""

from modules.shared.src.system.contract_config_adapter_port import ConfigAdapterPort
from modules.shared.src.common.taxonomy_common_vo import MessageVO, ToggleVO
from modules.shared.src.common.taxonomy_config_vo import settings

__all__ = ["ConfigAdapterPort", "MessageVO", "ToggleVO", "settings"]


class ConfigMigrationAdapter(ConfigAdapterPort):
    """Infrastructure adapter for configuration management."""

    def load(self, source: str = "") -> dict:
        return {}

    def save(self, data: dict, source: str = "") -> ToggleVO:
        return ToggleVO(value=True)

    def get(self, key: str, default: object = None) -> object:
        return settings.get(key, default)

    def run_migrations(self, direction: str = "up") -> ToggleVO:
        return ToggleVO(value=True)


def create_system_config(data: dict) -> object:
    """
    Create system configuration by resolving provided data.

    Delegates resolution logic to Taxonomy SystemConfigResolver.
    """

    from src.core._02_capabilities._05_system.system_protocol import SystemConfigResolver

    return SystemConfigResolver.resolve_config(data)
