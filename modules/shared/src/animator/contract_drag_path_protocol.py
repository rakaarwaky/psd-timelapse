# PURPOSE: Protocol for drag-path generation (capability contract layer).

from abc import ABC, abstractmethod

from typing import TYPE_CHECKING

from ..common.taxonomy_common_vo import AnimationPath, Vector2

if TYPE_CHECKING:
    from ..common.taxonomy_common_vo import CountVO, ScalarVO
    from ..scripting.taxonomy_scripting_psd_vo import DirectionVO
else:
    CountVO = ScalarVO = DirectionVO = object


class DragPathGeneratorProtocol(ABC):
    """Protocol implemented by the drag-path capability.

    Decouples ``AnimationPathCreator`` (which orchestrates path creation)
    from the concrete ``DragPathGenerator`` capability, satisfying AES201
    (no capability->capability import).
    """

    @staticmethod
    @abstractmethod
    def generate_drag_path(
        target_position: Vector2,
        viewport_width: CountVO,
        viewport_height: CountVO,
        direction: DirectionVO = DirectionVO(value="auto"),
        duration: ScalarVO = ScalarVO(value=0.8),
        **kwargs: object,
    ) -> AnimationPath: ...
