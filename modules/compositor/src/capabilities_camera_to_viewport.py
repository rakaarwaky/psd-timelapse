"""
Module: camera_to_viewport.py

Tujuan:
    Camera coordinates → Viewport pixel coordinates

Masalah:
    Camera space (translated+scaled) must be mapped to output pixels

Solusi:
    Applies zoom factor: viewport_xy = camera_xy × zoom × (viewport_size / world_size)
"""

from __future__ import annotations

from .contract_compositor_protocol import (
    Vector2,
)


def camera_to_viewport(
    camera_pos: Vector2,
    zoom: float,
    output_width: int,
    output_height: int,
) -> Vector2:
    """
    Convert camera-relative position to viewport pixel coordinates.

    Applies zoom and centers on viewport.

    Args:
        camera_pos: Position relative to camera center.
        zoom: Camera zoom level.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        Position in viewport pixel coordinates.
    """
    scaled_x = camera_pos.x * zoom
    scaled_y = camera_pos.y * zoom

    viewport_x = scaled_x + output_width / 2
    viewport_y = scaled_y + output_height / 2

    return Vector2(viewport_x, viewport_y)
