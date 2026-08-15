"""
Purpose: Structural (duck-typed) contracts for camera-like and viewport-like objects consumed by the compositor's coordinate mapper.
"""

from typing import Protocol, runtime_checkable

from ..common.taxonomy_common_vo import ScalarVO, Vector2


@runtime_checkable
class CameraLike(Protocol):
    """Minimal camera surface used by CoordinateMapper."""

    position: Vector2
    zoom_level: ScalarVO

    def get_visible_rect(self) -> tuple[Vector2, Vector2]: ...


@runtime_checkable
class ViewportLike(Protocol):
    """Minimal viewport surface used by CoordinateMapper."""

    width: ScalarVO
    height: ScalarVO
