# PURPOSE: Protocol mirroring BrushAnimator (all methods, public + helpers).

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_domain_vo import BrushCursorEntityBase, BrushTool, LayerAnimState
from modules.shared.src.common.taxonomy_common_vo import AnimationPath, EasingCurve, Rect2D
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorEntity


class AnimateBrushProtocol(ABC):
    """Contract protocol for BrushAnimator; every capability method has a matching abstract method."""

    @abstractmethod
    def __call__(self: object, state: LayerAnimState, progress: float) -> None: ...

    @staticmethod
    @abstractmethod
    def animate_brush(state: LayerAnimState, progress: float, brush_tool: BrushTool | None, easing: EasingCurve | None) -> None: ...

    @staticmethod
    @abstractmethod
    def generate_brush_path(layer_bounds: Rect2D, complexity: int, duration: float, brush_size: float) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float) -> float: ...

    @staticmethod
    @abstractmethod
    def update_brush_action(state: LayerAnimState, action: object, progress: float, animate_brush_fn: object) -> None: ...

    @staticmethod
    @abstractmethod
    def get_brush_diameter(brush: BrushCursorEntityBase) -> float: ...

    @staticmethod
    @abstractmethod
    def get_effective_radius(brush: BrushCursorEntityBase) -> float: ...

    @staticmethod
    @abstractmethod
    def get_effective_opacity(brush: BrushCursorEntityBase) -> float: ...

    @staticmethod
    @abstractmethod
    def is_brush_painting(brush: BrushCursorEntityBase) -> bool: ...

    @staticmethod
    @abstractmethod
    def brush_entity_to_summary(entity: CursorEntity) -> dict: ...

    @staticmethod
    @abstractmethod
    def is_brush_type(entity: CursorEntity) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_drag_type(entity: CursorEntity) -> bool: ...
