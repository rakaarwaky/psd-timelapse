"""
Module: contract_camera_viewport_port.py

Tujuan:
    Structural (duck-typed) contracts for camera-like and viewport-like objects
    consumed by the compositor's coordinate mapper.

Masalah:
    The legacy `src.core...graphics.camera_like` / `viewport_like` ports were
    deleted in the refactor; the compositor mapper only needs the minimal
    surface it actually touches (position, zoom, visible-rect, dimensions).

Solusi:
    Define `CameraLike` / `ViewportLike` as runtime-checkable Protocols in the
    compositor domain so the mapper stays self-contained (no cross-module deps).
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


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
