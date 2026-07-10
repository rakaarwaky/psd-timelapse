# PURPOSE: Agent-level protocol for animator orchestrator

from abc import ABC, abstractmethod, abstractmethod


class Animator(ABC):
    """
    Role: The Motion Director
    Responsibility: Orchestrates movement, easing, keyframes, and
    temporal interpolation across the animation timeline.
    """

    @abstractmethod
    def create_animator(self, layer: object, config: object) -> object:
        """Factory: Create an animator entity."""
        ...

    @abstractmethod
    def create_animation_path(self, target: object, config: object) -> object:
        """Factory: Create an animation path."""
        ...

    @abstractmethod
    def create_brush_tool_for_layer(self, layer_bounds: object, hardness: float) -> object:
        """Factory: Create a brush tool for a specific layer."""
        ...

    @abstractmethod
    def generate_reveal_mask(self, layer: object, path: object, progress: float) -> object:
        """Generate a reveal mask for an animation sequence."""
        ...

    @abstractmethod
    def apply_animation(self, layer: object, action: object, progress: float) -> object:
        """Apply animation action to a layer to generate its RenderState at a given progress."""
        ...

    @abstractmethod
    def calculate_timeline(
        self, plan: object, world_id: object, validate_causality: bool = True
    ) -> object:
        """Transform an AnimationPlan into a TimelineAggregate."""
        ...
