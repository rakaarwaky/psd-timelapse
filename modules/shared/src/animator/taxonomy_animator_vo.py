# PURPOSE: Animation value objects: EasingCurve, ActionType

from dataclasses import dataclass, field
from enum import StrEnum


# ── Brush Size ──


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


# ── Brush Pressure ──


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


# ── Brush Opacity ──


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


# ── Drag Speed ──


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


# ── Drag Distance ──


@dataclass(frozen=True)
class DragDistance:
    """Total drag displacement (pixels)."""

    pixels: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(0.0, self.pixels))

    @property
    def is_zero(self) -> bool:
        return self.pixels < 0.5


# ── Drag Offset ──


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


__all__ = [
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    "ActionType",
    "ActionCategory",
    "Alignment",
    "BrushPathType",
    "BrushType",
    "CursorType",
    "EasingFunction",
    "EmotionalState",
    "LayoutDirection",
    "Speed",
    "VisibilityState",
    "TemporalViolationType",
]


# ── Animator Domain Enumerations ──


class ActionType(StrEnum):
    GENERIC = "generic"
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"


class ActionCategory(StrEnum):
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"
    EFFECT = "effect"
    STRUCTURAL = "structural"
    DRAG = "drag"


class Alignment(StrEnum):
    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


class BrushPathType(StrEnum):
    CURVED = "curved"
    STRAIGHT = "straight"


class BrushType(StrEnum):
    ROUND = "round"
    FLAT = "flat"
    SOFT = "soft"


class CursorType(StrEnum):
    BRUSH = "brush"
    DRAG = "drag"
    ERASER = "eraser"


class EasingFunction(StrEnum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"


class EmotionalState(StrEnum):
    FOCUSED = "focused"
    NEUTRAL = "neutral"
    RELAXED = "relaxed"


class LayoutDirection(StrEnum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    DIAGONAL_UP = "diagonal_up"
    DIAGONAL_DOWN = "diagonal_down"


class Speed(StrEnum):
    ZERO = "zero"
    SLOW = "slow"
    NORMAL = "normal"
    FAST = "fast"


class VisibilityState(StrEnum):
    VISIBLE = "visible"
    HIDDEN = "hidden"


class TemporalViolationType(StrEnum):
    FRAME_SKIP = "FRAME_SKIP"
    EFFECT_BEFORE_CAUSE = "EFFECT_BEFORE_CAUSE"
    CIRCULAR_DEPENDENCY = "CIRCULAR_DEPENDENCY"


# ── Generic wrapper VOs (AES402 compliance) ──


@dataclass(frozen=True)
class RawStringVO:
    """Generic raw input string (parser input, external data)."""

    value: str = ""


@dataclass(frozen=True)
class NameStringVO:
    """Generic name identifier string."""

    value: str = ""


@dataclass(frozen=True)
class SummaryDictVO:
    """Generic summary dictionary returned by entity-to-summary methods."""

    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CoordinateTupleVO:
    """A 2D coordinate as (x, y) tuple."""

    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class SizeTupleVO:
    """A 2D size as (width, height) tuple."""

    width: int = 0
    height: int = 0


@dataclass(frozen=True)
class KwargsDictVO:
    """Flexible keyword arguments container."""

    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class EntityRefVO:
    """Generic entity reference (opaque object wrapper)."""

    ref: object = None


@dataclass(frozen=True)
class ProcessorRefVO:
    """Generic processor/handler reference."""

    ref: object = None


@dataclass(frozen=True)
class ActionRefVO:
    """Generic action reference."""

    ref: object = None
