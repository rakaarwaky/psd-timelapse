"""
Module: get_visible_world_rect.py

Tujuan:
    Camera + Viewport → Visible world rectangle

Masalah:
    Need to know which portion of the world is visible for culling

Solusi:
    Computes the world-space rectangle visible through the current camera/viewport
"""

from __future__ import annotations

from typing import Any

from ..system_protocol import (
    Rect,
)


def get_visible_world_rect(
    camera_get_visible_rect: Any,
    output_width: int,
    output_height: int,
) -> Rect:
    """
    Get the world-space rectangle currently visible.

    Args:
        camera_get_visible_rect: Camera's get_visible_rect method.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        The world-space rectangle that is currently visible.
    """
    return camera_get_visible_rect(output_width, output_height)  # type: ignore[no-any-return]
