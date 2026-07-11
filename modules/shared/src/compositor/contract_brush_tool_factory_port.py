# PURPOSE: Port for creating brush tool instances

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO, Rect2D


class BrushToolFactoryProtocol(ABC):
    """Outbound port for brush tool factory operations."""

    @abstractmethod
    def __call__(self, bounds: Rect2D) -> ImageBufferVO: ...
