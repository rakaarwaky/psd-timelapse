"""
Module: viewport_to_world.py

Tujuan:
    Viewport pixel coordinates → World coordinates (full chain)

Masalah:
    Direct viewport-to-world mapping bypasses the intermediate camera space

Solusi:
    Compound transform: viewport → camera (reverse zoom) → world (reverse pan)
"""

from __future__ import annotations

from .capabilities_camera_to_world import (
    camera_to_world,
)
from .capabilities_viewport_to_camera import (
    viewport_to_camera,
)
from .contract_compositor_protocol import (
    Vector2,
)


def viewport_to_world(
    viewport_pos: Vector2,
    camera_position: Vector2,
    zoom: float,
    output_width: int,
    output_height: int,
) -> Vector2:
    """
    Direct conversion from viewport pixels to world space.

    Args:
        viewport_pos: Position in viewport pixels.
        camera_position: Camera center position in world space.
        zoom: Camera zoom level.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        Position in world space.
    """
    camera_pos = viewport_to_camera(viewport_pos, zoom, output_width, output_height)
    return camera_to_world(camera_pos, camera_position)
