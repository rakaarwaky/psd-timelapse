# PURPOSE: Agent-level protocol for animator orchestrator

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import AnimationAction, AnimationConfig, AnimationPath, Rect2D, ScalarVO
from ..compositor.taxonomy_compositor_layer_entity import VisualLayer


class Animator(ABC):
    """
    Role: The Motion Director
    Responsibility: Orchestrates movement, easing, keyframes, and
    temporal interpolation across the animation timeline.
    """

    @abstractmethod
    def create_animator(self, layer: VisualLayer, config: AnimationConfig) -> VisualLayer:
        """Factory: Create an animator entity."""
        ...

    @abstractmethod
    def create_animation_path(self, target: VisualLayer, config: AnimationConfig) -> AnimationPath:
        """Factory: Create an animation path."""
        ...

    @abstractmethod
    def create_brush_tool_for_layer(self, layer_bounds: Rect2D, hardness: ScalarVO) -> object:
        """Factory: Create a brush tool for a specific layer."""
        ...

    @abstractmethod
    def generate_reveal_mask(self, layer: VisualLayer, path: AnimationPath, progress: ScalarVO) -> VisualLayer:
        """Generate a reveal mask for an animation sequence."""
        ...

    @abstractmethod
    def apply_animation(self, layer: VisualLayer, action: AnimationAction, progress: ScalarVO) -> VisualLayer:
        """Apply animation action to a layer to generate its RenderState at a given progress."""
        ...

    @abstractmethod
    def calculate_timeline(
        self, plan: object, world_id: object, validate_causality: bool = True
    ) -> object:
        """Transform an AnimationPlan into a TimelineAggregate."""
        ...
