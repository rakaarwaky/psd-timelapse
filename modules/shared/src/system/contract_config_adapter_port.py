# PURPOSE: Config management adapter port (system config concern)

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import (
    ToggleVO, SourceVO, ConfigKeyVO, ConfigDataVO, DirectionVO,
)


class ConfigAdapterPort(ABC):
    """Port satisfied by the configuration management adapter."""

    @abstractmethod
    def load(self, source: SourceVO = SourceVO()) -> ConfigDataVO: ...

    @abstractmethod
    def save(self, data: ConfigDataVO, source: SourceVO = SourceVO()) -> ToggleVO: ...

    @abstractmethod
    def get(self, key: ConfigKeyVO, default: object = None) -> object: ...

    @abstractmethod
    def run_migrations(self, direction: DirectionVO = DirectionVO()) -> ToggleVO: ...


__all__ = ["ConfigAdapterPort"]
