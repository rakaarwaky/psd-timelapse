# PURPOSE: Port for executing drag animation logic

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import CountVO, DragState, ScalarVO, Vector2
from ..scripting.taxonomy_scripting_psd_vo import DirectionVO


class AnimateDragProtocol(ABC):
    """Outbound port for drag animation execution."""

    @abstractmethod
    def __call__(
        self,
        state: DragState,
        target_pos: Vector2,
        eased_progress: ScalarVO,
        raw_progress: ScalarVO,
        viewport_width: CountVO,
        viewport_height: CountVO,
        direction: DirectionVO = DirectionVO(value="auto"),
    ) -> None: ...
