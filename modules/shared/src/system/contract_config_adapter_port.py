# PURPOSE: Config management adapter port (system config concern)

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ToggleVO


class ConfigAdapterPort(ABC):
    """Port satisfied by the configuration management adapter."""

    @abstractmethod
    def load(self, source: str = "") -> dict: ...

    @abstractmethod
    def save(self, data: dict, source: str = "") -> ToggleVO: ...

    @abstractmethod
    def get(self, key: str, default=None): ...

    @abstractmethod
    def run_migrations(self, direction: str = "up") -> ToggleVO: ...


__all__ = ["ConfigAdapterPort"]
