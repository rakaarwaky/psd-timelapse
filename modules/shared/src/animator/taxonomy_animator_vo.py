# PURPOSE: Animator manifest value objects representing outputs.

import json
from dataclasses import asdict, dataclass, field

from modules.shared.src.animator.taxonomy_animator_constant import (
    SILK_EASE_BISECTION_ITERATIONS,
    SILK_EASE_HIGH_CONTROL,
    SILK_EASE_LOW_CONTROL,
    SILK_EASE_RETURN_HIGH_CONTROL,
    SILK_EASE_RETURN_LOW_CONTROL,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D


def cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
    """Evaluate one axis of a cubic bezier at parameter t."""
    inverse = 1.0 - t
    return (
        3.0 * inverse * inverse * t * p1
        + 3.0 * inverse * t * t * p2
        + t * t * t
    )


def silk_ease(progress: float) -> float:
    """Map linear progress through the shared smooth in-out bezier ease.

    Lives in the taxonomy layer so Animator capabilities and Compositor
    utilities can share the exact same curve without cross-utility imports.
    """
    clamped = min(max(progress, 0.0), 1.0)
    if clamped <= 0.0:
        return 0.0
    if clamped >= 1.0:
        return 1.0
    low, high = 0.0, 1.0
    for _ in range(SILK_EASE_BISECTION_ITERATIONS):
        midpoint = (low + high) / 2.0
        x = cubic_bezier_axis(
            midpoint, SILK_EASE_LOW_CONTROL, SILK_EASE_HIGH_CONTROL
        )
        if x < clamped:
            low = midpoint
        else:
            high = midpoint
    return cubic_bezier_axis(
        (low + high) / 2.0,
        SILK_EASE_RETURN_LOW_CONTROL,
        SILK_EASE_RETURN_HIGH_CONTROL,
    )


@dataclass(frozen=True)
class FrameNumber:
    """Frame number index in timeline."""

    value: int = 0


@dataclass(frozen=True)
class MotionKeyframeVO:
    """Position and opacity keyframe for layer motion generation."""

    frame: int
    x: float
    y: float
    opacity: float


@dataclass(frozen=True)
class BrushKeyframeVO:
    """Brush parameters keyframe for pixel reveal animation."""

    frame: int
    pressure: float
    size: float
    opacity: float


@dataclass(frozen=True)
class DragKeyframeVO:
    """Offset/position keyframe for layer drag animation."""

    frame: int
    x: float
    y: float


@dataclass(frozen=True)
class SourceDirectionVO:
    """Validated source edge for deterministic layer entrance."""

    value: str = "top"

    def __post_init__(self) -> None:
        valid = {
            "top",
            "bottom",
            "left",
            "right",
            "center",
            "top-left",
            "top-right",
            "bottom-left",
            "bottom-right",
        }
        if self.value not in valid:
            raise ValueError(f"Invalid source direction: {self.value}")


@dataclass(frozen=True)
class FrameRangeVO:
    """Inclusive frame interval for one layer animation."""

    start: FrameNumber
    end: FrameNumber

    def __post_init__(self) -> None:
        if self.start.value < 0 or self.end.value < self.start.value:
            raise ValueError("FrameRangeVO requires 0 <= start <= end")


@dataclass(frozen=True)
class AnimatorLayerManifestVO:
    """Animation keyframes and mandatory metadata carried from Scripting."""

    layer_id: str
    name: str
    animation_type: str
    source_direction: SourceDirectionVO
    frame_range: FrameRangeVO
    bounds: Rect2D
    visible: bool = True
    motion_keyframes: list[MotionKeyframeVO] = field(default_factory=list)
    brush_keyframes: list[BrushKeyframeVO] = field(default_factory=list)
    drag_keyframes: list[DragKeyframeVO] = field(default_factory=list)


@dataclass(frozen=True)
class AnimatorManifestVO:
    """Root manifest combining overall animation configurations and layers."""

    total_frames: int
    fps: float
    duration_seconds: float
    layers: dict[str, AnimatorLayerManifestVO] = field(default_factory=dict)
    camera_keyframes: list[object] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


__all__ = [
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "BrushKeyframeVO",
    "DragKeyframeVO",
    "FrameNumber",
    "FrameRangeVO",
    "MotionKeyframeVO",
    "SourceDirectionVO",
    "cubic_bezier_axis",
    "silk_ease",
]
