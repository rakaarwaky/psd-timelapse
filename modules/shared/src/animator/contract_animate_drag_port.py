# PURPOSE: Port for executing drag animation logic

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, Vector2


class AnimateDragProtocol(ABC):
    """Outbound port for drag animation execution."""

    @abstractmethod
    def __call__(
        self,
        state: object,
        target_pos: Vector2,
        eased_progress: ScalarVO,
        raw_progress: ScalarVO,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
    ) -> None: ...
