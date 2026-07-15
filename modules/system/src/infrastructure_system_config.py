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


