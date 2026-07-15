# PURPOSE: Protocol for animation path builder capabilities.

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import (
    AnimationPath,
    CountVO,
    Duration,
    ScalarVO,
    Vector2,
)
from ..animator.taxonomy_animator_bezier_vo import cubic_bezier_point
from ..animator.taxonomy_animator_constant import DEFAULT_BRUSH_SIZE
from ..scripting.taxonomy_scripting_psd_vo import CanvasHeightVO, CanvasWidthVO
from ..scripting.taxonomy_scripting_narrative_vo import PathDirection
from .taxonomy_animator_vo import BrushPathType, RawStringVO


class AnimationPathBuilderProtocol(ABC):
    """Protocol for animation path building capabilities."""

    @staticmethod
    @abstractmethod
    def generate_bezier_curve(
        p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2,
        segments: CountVO,
    ) -> list[Vector2]: ...

    @staticmethod
    @abstractmethod
    def interpolate_linear(start: Vector2, end: Vector2, t: ScalarVO) -> Vector2: ...

    @staticmethod
    @abstractmethod
    def ease_in_out(t: ScalarVO) -> ScalarVO: ...

    @staticmethod
    @abstractmethod
    def interpolate_path(path: AnimationPath, progress: ScalarVO) -> Vector2: ...

    @staticmethod
    @abstractmethod
    def normalize_path_direction(raw: RawStringVO) -> PathDirection: ...

    @staticmethod
    @abstractmethod
    def generate_quadratic_motion(
        start: Vector2,
        control: Vector2,
        end: Vector2,
        duration: Duration,
        segments: CountVO,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def create_animation_path(
        target: Vector2,
        viewport_width: CanvasWidthVO,
        viewport_height: CanvasHeightVO,
        path_type: BrushPathType = BrushPathType.CURVED,
        **kwargs: object,
    ) -> AnimationPath: ...
