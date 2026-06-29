"""Goal: Spatial coordinate and measurement value objects — positions, angles, zoom, dimensions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Type, Dict
import math


# ── Point ──


@dataclass(frozen=True)
class WorldCoordinate:
    """Position in world (PSD canvas) space."""

    x: float = 0.0
    y: float = 0.0

    def distance_to(self, other: "WorldCoordinate") -> float:
        return float(((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5)

    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(
        cls: Type["WorldCoordinate"], data: Dict[str, float]
    ) -> "WorldCoordinate":
        return cls(x=float(data.get("x", 0)), y=float(data.get("y", 0)))


@dataclass(frozen=True)
class ViewportCoordinate:
    """Position in output viewport (video frame) space."""

    x: float = 0.0
    y: float = 0.0

    @property
    def as_tuple(self) -> tuple:
        return (self.x, self.y)


@dataclass(frozen=True)
class Vector2D:
    """2D displacement vector."""

    dx: float = 0.0
    dy: float = 0.0

    @property
    def magnitude(self) -> float:
        return float((self.dx**2 + self.dy**2) ** 0.5)

    def normalize(self) -> "Vector2D":
        mag = self.magnitude
        if mag == 0:
            return Vector2D(0, 0)
        return Vector2D(self.dx / mag, self.dy / mag)


# ── Angle ──


@dataclass(frozen=True)
class RotationAngle:
    """Rotation angle value object (degrees)."""

    degrees: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "degrees", self.degrees % 360)

    @property
    def radians(self) -> float:
        return math.radians(self.degrees)

    @property
    def is_zero(self) -> bool:
        return abs(self.degrees) < 0.01 or abs(self.degrees) > 359.99

    def add(self, delta: float) -> "RotationAngle":
        return RotationAngle(degrees=(self.degrees + delta) % 360)

    def delta_to(self, target: "RotationAngle") -> float:
        """Shortest rotation delta (-180 to 180)."""
        diff = target.degrees - self.degrees
        if diff > 180:
            return diff - 360
        elif diff < -180:
            return diff + 360
        return diff


# ── Zoom ──


@dataclass(frozen=True)
class ZoomLevel:
    """Camera zoom multiplier (1.0 = 100%)."""

    multiplier: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "multiplier", max(0.01, self.multiplier))

    @property
    def is_default(self) -> bool:
        return abs(self.multiplier - 1.0) < 0.01

    @property
    def is_zoomed_in(self) -> bool:
        return self.multiplier > 1.0

    def apply_to(self, dimension: float) -> float:
        return dimension * self.multiplier


# ── Pixel Dimensions ──


@dataclass(frozen=True)
class PixelDimension:
    """Pixel dimensions value object."""

    width: int = 1920
    height: int = 1080

    @classmethod
    def zero(cls) -> "PixelDimension":
        return cls(width=0, height=0)

    @property
    def as_tuple(self) -> tuple:
        return (self.width, self.height)

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height if self.height > 0 else 1.0

    @property
    def total_pixels(self) -> int:
        return self.width * self.height

    @property
    def is_landscape(self) -> bool:
        return self.width > self.height

    @property
    def is_portrait(self) -> bool:
        return self.height > self.width

    @property
    def is_square(self) -> bool:
        return self.width == self.height

    def to_dict(self) -> Dict[str, int]:
        return {"w": self.width, "h": self.height}

    @classmethod
    def from_dict(
        cls: Type["PixelDimension"], data: Dict[str, int]
    ) -> "PixelDimension":
        return cls(width=data.get("w", 1920), height=data.get("h", 1080))

    def scale_by(self, factor: float) -> "PixelDimension":
        return PixelDimension(
            width=int(self.width * factor), height=int(self.height * factor)
        )


Resolution = PixelDimension


# ── Viewport Dimensions ──


@dataclass(frozen=True)
class ViewportDimensions:
    """Output viewport dimensions with pixel ratio support."""

    width: int = 1920
    height: int = 1080
    pixel_ratio: float = 1.0

    @property
    def effective_width(self) -> float:
        return self.width * self.pixel_ratio

    @property
    def effective_height(self) -> float:
        return self.height * self.pixel_ratio

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height if self.height > 0 else 1.0

    @property
    def total_effective_pixels(self) -> int:
        return int(self.effective_width * self.effective_height)


# ── Distance ──


@dataclass(frozen=True)
class Distance:
    """Spatial distance value object (pixels)."""

    pixels: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "pixels", max(0.0, self.pixels))

    @property
    def is_zero(self) -> bool:
        return self.pixels < 0.01

    def __add__(self, other: "Distance") -> "Distance":
        return Distance(pixels=self.pixels + other.pixels)

    def __sub__(self, other: "Distance") -> "Distance":
        return Distance(pixels=max(0.0, self.pixels - other.pixels))


# ── Camera Config ──


@dataclass(frozen=True)
class CameraConfig:
    """Default camera configuration."""

    zoom_step_factor: float = 1.2
    default_is_locked: bool = False

    @property
    def zoom_in_factor(self) -> float:
        return self.zoom_step_factor

    @property
    def zoom_out_factor(self) -> float:
        return 1.0 / self.zoom_step_factor


__all__ = [
    # Coordinates
    "WorldCoordinate",
    "ViewportCoordinate",
    "Vector2D",
    # Angle & Zoom
    "RotationAngle",
    "ZoomLevel",
    # Dimensions
    "PixelDimension",
    "Resolution",
    "ViewportDimensions",
    "Distance",
    # Config
    "CameraConfig",
]
