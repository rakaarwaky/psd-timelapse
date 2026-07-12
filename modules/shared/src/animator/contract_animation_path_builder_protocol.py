# PURPOSE: Protocol for animation path builder capabilities.

from abc import ABC, abstractmethod
from typing import List

from modules.shared.src.common.taxonomy_common_vo import AnimationPath, Vector2
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    AnimationCurve,
    MotionPath,
    TemporalState,
)
from modules.shared.src.animator.taxonomy_animator_vo import EasingFunction, Speed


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
