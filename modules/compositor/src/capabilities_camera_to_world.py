"""
Module: camera_to_world.py

Tujuan:
    Camera coordinates → World coordinates

Masalah:
    Camera offset must be reversed to get absolute positions

Solusi:
    Reverses pan: world_xy = camera_xy + camera.position
"""

from __future__ import annotations

from .contract_compositor_protocol import (
    Vector2,
)


def camera_to_world(camera_pos: Vector2, camera_position: Vector2) -> Vector2:
    """
    Convert camera-relative coordinates back to world space.

    Args:
        camera_pos: Position relative to camera center.
        camera_position: Camera center position in world space.

    Returns:
        Position in world space.
    """
    return camera_pos.add(camera_position)
