# PURPOSE: Animator manifest value objects representing outputs.

from dataclasses import dataclass, field
from typing import Dict, List
from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe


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
class AnimatorLayerManifestVO:
    """Group of animation keyframes associated with a specific layer."""

    layer_id: str
    motion_keyframes: List[MotionKeyframeVO] = field(default_factory=list)
    brush_keyframes: List[BrushKeyframeVO] = field(default_factory=list)
    drag_keyframes: List[DragKeyframeVO] = field(default_factory=list)


@dataclass(frozen=True)
class AnimatorManifestVO:
    """Root manifest combining overall animation configurations, layers, and camera."""

    total_frames: int
    fps: float
    duration_seconds: float
    layers: Dict[str, AnimatorLayerManifestVO] = field(default_factory=dict)
    camera_keyframes: List[CameraKeyframe] = field(default_factory=list)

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

    def scale_by(self, factor: float) -> "BrushSize":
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

    def __mul__(self, factor: float) -> "BrushPressure":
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

    def blend_with(self, other: "BrushOpacity", factor: float = 0.5) -> "BrushOpacity":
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
    def slow(cls) -> "DragSpeed":
        return cls(pixels_per_second=100.0)

    @classmethod
    def normal(cls) -> "DragSpeed":
        return cls(pixels_per_second=500.0)

    @classmethod
    def fast(cls) -> "DragSpeed":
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


# ── Stubs for AnimateBrushProtocol abstract methods ──
# These types were removed in commit 528cbdf but the protocol still
# references them in abstract method signatures. Kept here as stubs
# so the protocol can be imported without breaking the import graph.


class BrushTool:
    """Stub — original type removed during animator refactoring."""

    pass


@dataclass(frozen=True)
class LayerAnimState:
    """Stub — original type removed during animator refactoring."""

    layer_id: str = ""
    visible: bool = True
    opacity: float = 1.0


@dataclass(frozen=True)
class BrushSize:
    """Stub — brush tool size value object (pixels)."""

    pixels: float = 10.0

    @property
    def radius(self) -> float:
        return self.pixels / 2.0


@dataclass(frozen=True)
class ActionRefVO:
    """Stub — generic action reference."""

    ref: object = None


@dataclass(frozen=True)
class EntityRefVO:
    """Stub — generic entity reference (opaque object wrapper)."""

    ref: object = None


@dataclass(frozen=True)
class ProcessorRefVO:
    """Stub — generic processor/handler reference."""

    ref: object = None


@dataclass(frozen=True)
class SummaryDictVO:
    """Stub — generic summary dictionary returned by entity-to-summary methods."""

    data: dict = field(default_factory=dict)
