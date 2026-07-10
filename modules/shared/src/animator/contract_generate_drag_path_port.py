# PURPOSE: Port for generating drag path trajectories

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import Vector2, AnimationPath


class GenerateDragPathProtocol(ABC):
    """Outbound port for drag path generation."""

    @abstractmethod
    def __call__(
        self,
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
    ) -> AnimationPath: ...
