"""Goal: Brush and drag property value objects — size, pressure, speed, distance."""

from __future__ import annotations

from dataclasses import dataclass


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
]
