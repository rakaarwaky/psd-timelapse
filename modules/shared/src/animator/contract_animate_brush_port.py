# PURPOSE: Port for executing brush animation logic

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, BrushState


class AnimateBrushProtocol(ABC):
    """Outbound port for brush animation execution."""

    @abstractmethod
    def __call__(self, state: BrushState, progress: ScalarVO) -> None: ...
