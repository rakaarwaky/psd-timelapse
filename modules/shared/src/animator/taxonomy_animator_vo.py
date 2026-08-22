# PURPOSE: Animator manifest value objects representing outputs.

from dataclasses import dataclass, field

from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe
from modules.shared.src.common.taxonomy_common_vo import FrameNumber, Rect2D
from modules.shared.src.common.taxonomy_common_vo import Rect2D


@dataclass(frozen=True)
class FrameNumber:
    """Frame number index in timeline."""

    value: int = 0


@dataclass(frozen=True)
class CameraKeyframe:
    """A single camera keyframe."""

    frame: int
    center_x: float
    center_y: float
    zoom: float
    action_hint: str = "hold"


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
    motion_keyframes: list[MotionKeyframeVO] = field(default_factory=list)
    brush_keyframes: list[BrushKeyframeVO] = field(default_factory=list)
    drag_keyframes: list[DragKeyframeVO] = field(default_factory=list)


@dataclass(frozen=True)
class AnimatorManifestVO:
    """Root manifest combining overall animation configurations, layers, and camera."""

    total_frames: int
    fps: float
    duration_seconds: float
    layers: dict[str, AnimatorLayerManifestVO] = field(default_factory=dict)
    camera_keyframes: list[CameraKeyframe] = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict

        return json.dumps(asdict(self), indent=2)


# ── Brush & Drag Property Value Objects ──


@dataclass(frozen=True)
class BrushSize:
    """Brush tool size value object (pixels)."""

    pixels: float = 10.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(1.0, self.pixels))

    @property
    def radius(self) -> float:
        return self.pixels / 2.0

    @property
    def area(self) -> float:
        import math

        return math.pi * self.radius**2

    def scale_by(self, factor: float) -> BrushSize:
        return BrushSize(pixels=self.pixels * factor)


@dataclass(frozen=True)
class BrushPressure:
    """Brush pressure value (0.0 = lightest, 1.0 = heaviest)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @property
    def is_full_pressure(self) -> bool:
        return self.value >= 0.99

    @property
    def is_light_touch(self) -> bool:
        return self.value < 0.2

    def __mul__(self, factor: float) -> BrushPressure:
        return BrushPressure(value=self.value * factor)


@dataclass(frozen=True)
class BrushOpacity:
    """Brush opacity value (0.0 = transparent, 1.0 = opaque)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @property
    def is_transparent(self) -> bool:
        return self.value < 0.01

    @property
    def is_opaque(self) -> bool:
        return self.value >= 0.99

    def blend_with(self, other: BrushOpacity, factor: float = 0.5) -> BrushOpacity:
        """Blend two opacity values."""
        blended = self.value * (1 - factor) + other.value * factor
        return BrushOpacity(value=blended)


@dataclass(frozen=True)
class DragSpeed:
    """Drag movement speed (pixels per second)."""

    pixels_per_second: float = 500.0

    def __post_init__(self):
        object.__setattr__(self, "pixels_per_second", max(0.0, self.pixels_per_second))

    @property
    def is_static(self) -> bool:
        return self.pixels_per_second < 1.0

    @classmethod
    def slow(cls) -> DragSpeed:
        return cls(pixels_per_second=100.0)

    @classmethod
    def normal(cls) -> DragSpeed:
        return cls(pixels_per_second=500.0)

    @classmethod
    def fast(cls) -> DragSpeed:
        return cls(pixels_per_second=1000.0)

    def distance_in_time(self, seconds: float) -> float:
        return self.pixels_per_second * seconds


@dataclass(frozen=True)
class DragDistance:
    """Total drag displacement (pixels)."""

    pixels: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(0.0, self.pixels))

    @property
    def is_zero(self) -> bool:
        return self.pixels < 0.5


@dataclass(frozen=True)
class DragOffset:
    """Offset between cursor position and layer position."""

    dx: float = 0.0
    dy: float = 0.0

    @property
    def magnitude(self) -> float:
        return float((self.dx**2 + self.dy**2) ** 0.5)

    def apply_to(self, x: float, y: float) -> tuple:
        return (x - self.dx, y - self.dy)
