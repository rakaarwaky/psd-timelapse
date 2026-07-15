"""
Purpose: Structural (duck-typed) contracts for camera-like and viewport-like objects consumed by the compositor's coordinate mapper.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..common.taxonomy_common_vo import ScalarVO, Vector2


@runtime_checkable
class CameraLike(Protocol):
    """Minimal camera surface used by CoordinateMapper."""

    position: Any  # Vector2-like (supports .subtract/.add)
    zoom_level: float

    def get_visible_rect(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class ViewportLike(Protocol):
    """Minimal viewport surface used by CoordinateMapper."""

    class _Dimensions:
        width: float
        height: float

    dimensions: _Dimensions
