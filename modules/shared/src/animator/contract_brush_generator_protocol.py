# PURPOSE: Protocol for brush generator capabilities.

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushPathType,
    BrushTool,
    LayerAnimState,
    LayerEntity,
    Pressure,
    Rect,
)
from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    EasingCurve,
    Rect2D,
    Vector2,
)


class BrushGeneratorProtocol(ABC):
    """Protocol for brush generator capabilities."""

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
    def create_brush_tool_for_layer(layer_bounds: Rect, hardness: float = 0.3) -> BrushTool: ...
