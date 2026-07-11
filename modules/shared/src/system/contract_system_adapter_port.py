# PURPOSE: System-specific infrastructure adapter ports

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import MessageVO
from ..common.contract_adapter_port import (
    CachePort,
    SystemMonitorPort,
)


class SystemAdapterPort(ABC):
    """Marker base class for system infrastructure adapters.

    All system-side adapter ports are defined once in
    ``common/contract_adapter_port.py`` and re-exported here to give
    consumers a stable, feature-scoped import path. Implementations
    should inherit from the specific port class they satisfy.
    """

    @abstractmethod
    def adapter_layer(self) -> MessageVO:
        """Return the adapter layer identifier (always 'system')."""
        ...


__all__ = [
    "CachePort",
    "SystemAdapterPort",
    "SystemMonitorPort",
]
