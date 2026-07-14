"""
Module: geometry_helpers.py

Tujuan:
    Geometry taxonomy types → Validation and construction helpers

Masalah:
    Geometry, spatial, and temporal symbols are exported by the System protocol
    but never referenced in any System file

Solusi:
    Helper module providing geometry type validation and construction utilities
"""

from __future__ import annotations

from typing import Any, Dict, Type

from .contract_compositor_protocol import (
    Angle,
    Duration,
    FontLike,
    PixelDimension,
    Rect2D,
    Transform2D,
    Vector2D,
    Viewport,
)
from src.core._01_taxonomy._01_value_objects._01_geometry import (
    BaseCoordinateSpace,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.geometry import (
    BaseScale,
    BaseZIndex,
)

# Geometry type catalog
_GEOMETRY_TYPES: Dict[str, Type[Any]] = {
    "angle": Angle,
    "coordinate_space": BaseCoordinateSpace,
    "scale": BaseScale,
    "z_index": BaseZIndex,
    "duration": Duration,
    "font_like": FontLike,
    "pixel_dimension": PixelDimension,
    "rect2d": Rect2D,
    "transform2d": Transform2D,
    "vector2d": Vector2D,
    "viewport": Viewport,
}


def create_identity_transform() -> Transform2D:
    """Create an identity Transform2D (no translation, no rotation, unit scale)."""
    return Transform2D(
        position=Vector2D(x=0.0, y=0.0),
        scale=BaseScale(x=1.0, y=1.0) if hasattr(BaseScale, "__init__") else None,
        rotation=Angle(degrees=0.0),
    )


def create_viewport_dimensions(width: int, height: int) -> PixelDimension:
    """Create a PixelDimension from width and height."""
    return PixelDimension(width=width, height=height)


def create_bounding_rect(x: int, y: int, width: int, height: int) -> Rect2D:
    """Create a bounding Rect2D."""
    return Rect2D(x=x, y=y, width=width, height=height)


def zero_vector() -> Vector2D:
    """Create a zero Vector2D."""
    return Vector2D(x=0.0, y=0.0)


def default_duration(frames: int = 0, fps: int = 30) -> Duration:
    """Create a default Duration."""
    return Duration(frames=frames, fps=fps)


def get_geometry_type(name: str) -> Type[Any] | None:
    """Look up a geometry type by name."""
    return _GEOMETRY_TYPES.get(name)


def list_geometry_types() -> list[str]:
    """List all available geometry type names."""
    return sorted(_GEOMETRY_TYPES.keys())


def validate_coordinate_space(space: Any) -> bool:
    """Check if an object is a valid BaseCoordinateSpace derivative."""
    return (
        isinstance(space, BaseCoordinateSpace)
        if BaseCoordinateSpace is not type
        else True
    )


def validate_z_index(z: Any) -> bool:
    """Check if an object is a valid BaseZIndex derivative."""
    return isinstance(z, BaseZIndex) if BaseZIndex is not type else True


def get_viewport_type() -> type:
    """Return the Viewport type for isinstance checks."""
    return Viewport


def get_font_like_type() -> type:
    """Return the FontLike type for isinstance checks."""
    return FontLike
