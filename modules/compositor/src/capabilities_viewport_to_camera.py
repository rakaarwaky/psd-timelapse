"""
Module: viewport_to_camera.py

Tujuan:
    Viewport pixel coordinates → Camera coordinates

Masalah:
    Need to reverse zoom to go from pixels back to camera space

Solusi:
    Reverses zoom: camera_xy = viewport_xy / zoom / (viewport_size / world_size)
"""

from __future__ import annotations

from .contract_compositor_protocol import (
    Vector2,
)


def viewport_to_camera(
    viewport_pos: Vector2,
    zoom: float,
    output_width: int,
    output_height: int,
) -> Vector2:
    """
    Convert viewport pixel position back to camera space.

    Args:
        viewport_pos: Position in viewport pixels.
        zoom: Camera zoom level.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        Position relative to camera center.
    """
    centered_x = viewport_pos.x - output_width / 2
    centered_y = viewport_pos.y - output_height / 2

    camera_x = centered_x / zoom
    camera_y = centered_y / zoom

    return Vector2(camera_x, camera_y)
