# PURPOSE: Port for generating brush/drag paths

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import LayerCollectionVO, Rect2D, ScalarVO


class PathGeneratorProtocol(ABC):
    """Outbound port for path generation operations."""

    @abstractmethod
    def __call__(self, bounds: Rect2D, duration: ScalarVO, brush_size: ScalarVO) -> LayerCollectionVO: ...
