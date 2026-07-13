# PURPOSE: Protocol for animation path builder capabilities.

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import AnimationPath, Vector2
from ..scripting.taxonomy_scripting_narrative_vo import PathDirection


class AnimationPathBuilderProtocol(ABC):
    """Protocol for animation path building capabilities."""

    @staticmethod
    @abstractmethod
    def generate_bezier_curve(
        p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, segments: int = 100
    ) -> list[Vector2]: ...

    @staticmethod
    @abstractmethod
    def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2: ...

    @staticmethod
    @abstractmethod
    def ease_in_out(t: float) -> float: ...

    @staticmethod
    @abstractmethod
    def interpolate_path(path: AnimationPath, progress: float) -> Vector2: ...

    @staticmethod
    @abstractmethod
    def normalize_path_direction(raw: str) -> PathDirection: ...

    @staticmethod
    @abstractmethod
    def generate_quadratic_motion(
        start: Vector2,
        control: Vector2,
        end: Vector2,
        duration: float,
        segments: int = 600,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def create_animation_path(
        target: Vector2,
        viewport_width: int,
        viewport_height: int,
        path_type: str = "bezier",
        **kwargs: object,
    ) -> AnimationPath: ...
