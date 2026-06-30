"""
Module: world_to_viewport.py

Tujuan:
    World coordinates → Viewport pixel coordinates (full chain)

Masalah:
    Direct world-to-viewport mapping for efficiency

Solusi:
    Compound transform: world → camera (pan) → viewport (zoom scale)
"""

from __future__ import annotations

from ..system_protocol import (
    Vector2,
)
from src.core._02_capabilities._05_system._06_mappers.camera_to_viewport import (
    camera_to_viewport,
)
from src.core._02_capabilities._05_system._06_mappers.world_to_camera import (
    world_to_camera,
)


def world_to_viewport(
    world_pos: Vector2,
    camera_position: Vector2,
    zoom: float,
    output_width: int,
    output_height: int,
) -> Vector2:
    """
    Direct conversion from world space to viewport pixels.

    Args:
        world_pos: Position in world space.
        camera_position: Camera center position in world space.
        zoom: Camera zoom level.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        Position in viewport pixel coordinates.
    """
    camera_pos = world_to_camera(world_pos, camera_position)
    return camera_to_viewport(camera_pos, zoom, output_width, output_height)
