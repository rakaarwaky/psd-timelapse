# PURPOSE: Animation protocol (contract layer).

from abc import ABC, abstractmethod


class AnimationProtocol(ABC):
    """Protocol for animation capabilities."""

    @abstractmethod
    def animate_brush(self, state, progress):
        ...

    @abstractmethod
    def animate_drag(self, state, target_pos, eased_progress, raw_progress, viewport_width, viewport_height, direction):
        ...

    @abstractmethod
    def generate_drag_path(self, target_position, viewport_width, viewport_height, direction, duration):
        ...
