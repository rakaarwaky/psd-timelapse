# PURPOSE: Port for generating drag path trajectories

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import CountVO, ScalarVO, Vector2, AnimationPath
from ..scripting.taxonomy_scripting_psd_vo import DirectionVO


class GenerateDragPathProtocol(ABC):
    """Outbound port for drag path generation."""

    @abstractmethod
    def __call__(
        self,
        target_position: Vector2,
        viewport_width: CountVO,
        viewport_height: CountVO,
        direction: DirectionVO = DirectionVO(value="auto"),
        duration: ScalarVO = ScalarVO(value=0.8),
    ) -> AnimationPath: ...
