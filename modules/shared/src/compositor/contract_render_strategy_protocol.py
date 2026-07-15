"""Protocol for render strategy capability."""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ToggleVO, ImageBufferVO


class RenderStrategyProtocol(ABC):
    """Renders frames using a specific strategy (CPU, GPU, optimized)."""

    @abstractmethod
    def execute(self, frame: ImageBufferVO, **kwargs) -> ToggleVO: ...
