# PURPOSE: Port for creating brush tool instances

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class BrushToolFactoryProtocol(ABC):
    """Outbound port for brush tool factory operations."""

    @abstractmethod
    def __call__(self, bounds: tuple[int, int, int, int]) -> ImageBufferVO: ...
