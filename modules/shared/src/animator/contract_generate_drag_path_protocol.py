# PURPOSE: Protocol for generating drag path trajectories

from typing import Any, Protocol, runtime_checkable

from ..common.taxonomy_common_constant import Vector2, AnimationPath


@runtime_checkable
class GenerateDragPathProtocol(Protocol):
    """Protocol for generating drag animation paths."""

    def __call__(
        self,
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
        **kwargs: Any,
    ) -> AnimationPath: ...
