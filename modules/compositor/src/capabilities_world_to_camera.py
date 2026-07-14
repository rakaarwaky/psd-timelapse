"""
Module: world_to_camera.py

Tujuan:
    World coordinates → Camera coordinates

Masalah:
    World positions must be offset by camera pan position

Solusi:
    Applies pan: camera_xy = world_xy - camera.position
"""

from __future__ import annotations

from .contract_compositor_protocol import (
    Vector2,
)


def world_to_camera(world_pos: Vector2, camera_position: Vector2) -> Vector2:
    """
    Convert world coordinates to camera-relative coordinates.

    Args:
        world_pos: Position in world space.
        camera_position: Camera center position in world space.

    Returns:
        Position relative to camera center.
    """
    return world_pos.subtract(camera_position)
