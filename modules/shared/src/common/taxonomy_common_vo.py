"""Cross-module common primitive value objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID, uuid4


@dataclass(frozen=True)
class Uuid:
    """Universally unique identifier value object."""

    value: UUID = field(default_factory=uuid4)

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class FilePath:
    """Filesystem path value object."""

    value: str = ""


@dataclass(frozen=True)
class Duration:
    """Time duration in seconds."""

    seconds: float = 0.0


@dataclass(frozen=True)
class FrameCount:
    """Number of total frames."""

    value: int = 0


@dataclass(frozen=True)
class FrameRate:
    """Frames per second configuration."""

    fps: float = 30.0


@dataclass(frozen=True)
class Rect2D:
    """Two-dimensional rectangle geometry."""

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


@dataclass(frozen=True)
class Bounds:
    """Spatial bounds of a layer or region within the canvas."""

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    angle_degrees: float = 0.0

    @property
    def area(self) -> float:
        return float(self.width * self.height)


class BlendMode(Enum):
    """Photoshop layer blend modes."""

    NORMAL = "normal"
    DISSOLVE = "dissolve"
    DARKEN = "darken"
    MULTIPLY = "multiply"
    COLOR_BURN = "color_burn"
    LINEAR_BURN = "linear_burn"
    LIGHTEN = "lighten"
    SCREEN = "screen"
    COLOR_DODGE = "color_dodge"
    LINEAR_DODGE = "linear_dodge"
    OVERLAY = "overlay"
    SOFT_LIGHT = "soft_light"
    HARD_LIGHT = "hard_light"
    VIVID_LIGHT = "vivid_light"
    DIFFERENCE = "difference"
    EXCLUSION = "exclusion"
    HUE = "hue"
    SATURATION = "saturation"
    COLOR = "color"
    LUMINOSITY = "luminosity"


@dataclass(frozen=True)
class Opacity:
    """Visual opacity scalar between 0.0 and 1.0."""

    value: float = 1.0

    @classmethod
    def full(cls) -> Opacity:
        return cls(value=1.0)


__all__ = [
    "BlendMode",
    "Bounds",
    "Duration",
    "FilePath",
    "FrameCount",
    "FrameRate",
    "Opacity",
    "Rect2D",
    "Uuid",
]
