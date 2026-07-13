# PURPOSE: Protocol for brush animation execution

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    BrushTool,
    LayerAnimState,
)
from ..common.taxonomy_common_vo import AnimationPath, EasingCurve, Rect2D


class AnimateBrushProtocol(ABC):
    """Outbound port for brush animation execution."""

    @abstractmethod
    def __call__(self, state: LayerAnimState, progress: float) -> None: ...

    @staticmethod
    @abstractmethod
    def animate_brush(
        state: LayerAnimState,
        progress: float,
        brush_tool: BrushTool | None = None,
        easing: EasingCurve | None = None,
    ) -> None: ...

    @staticmethod
    @abstractmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float: ...

    @staticmethod
    @abstractmethod
    def update_brush_action(
        state: LayerAnimState,
        action: object,
        progress: float,
        animate_brush_fn: object,
    ) -> None: ...

    @staticmethod
    @abstractmethod
    def brush_entity_to_summary(entity: object) -> dict: ...
