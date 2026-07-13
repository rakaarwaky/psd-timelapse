# PURPOSE: Protocol for animation path builder capabilities.

from abc import ABC, abstractmethod
from typing import List

from ..common.taxonomy_common_vo import AnimationPath, Angle, Vector2
from ..animator.taxonomy_animator_domain_vo import (
    AnimationCurve,
    MotionPath,
)
from ..animator.taxonomy_animator_vo import EasingFunction, Speed
from ..scripting.taxonomy_scripting_narrative_vo import PathDirection


class AnimationPathBuilderProtocol(ABC):
    """Protocol for animation path building capabilities."""

    @staticmethod
    @abstractmethod
    def build_animation_curves(
        motion_paths: List[MotionPath],
        easing: EasingFunction = EasingFunction.EASE_IN_OUT,
        target_fps: int = 24,
        enable_jitter: bool = False,
    ) -> List[AnimationCurve]: ...

    @staticmethod
    @abstractmethod
    def calculate_motion_blur_intensity(
        speed: Speed,
        frame_rate: int,
        policy: object = None,
    ) -> float: ...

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
    def generate_motion(
        start: Vector2, end: Vector2, duration: float, segments: int = 600
    ) -> AnimationPath: ...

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
    def normalize_rotation(degrees: float) -> Angle: ...

    @staticmethod
    @abstractmethod
    def shortest_rotation_delta(from_degrees: float, to_degrees: float) -> float: ...

    @staticmethod
    @abstractmethod
    def angle_from_radians(radians: float) -> Angle: ...

    @staticmethod
    @abstractmethod
    def resolve_speed(pixels_per_second: float) -> Speed: ...

    @staticmethod
    @abstractmethod
    def resolve_speed_preset(preset: str) -> Speed: ...

    @staticmethod
    @abstractmethod
    def create_animation_path(
        target: Vector2,
        viewport_width: int,
        viewport_height: int,
        path_type: str = "bezier",
        **kwargs: object,
    ) -> AnimationPath: ...
