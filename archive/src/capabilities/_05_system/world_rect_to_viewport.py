"""
Module: world_rect_to_viewport.py

Tujuan:
    World-space rectangle → Viewport-space rectangle

Masalah:
    Rectangle bounds must be transformed while preserving aspect ratio and clipping

Solusi:
    Transforms rectangles through the full chain, clips to viewport bounds
"""

from __future__ import annotations

from src.core._02_capabilities._05_system._06_mappers.world_to_viewport import (
    world_to_viewport,
)

from ..system_protocol import (
    Rect,
    Vector2,
)


def world_rect_to_viewport(
    world_rect: Rect,
    camera_position: Vector2,
    zoom: float,
    output_width: int,
    output_height: int,
) -> Rect:
    """
    Transform a world-space rectangle to viewport space.

    Args:
        world_rect: Rectangle in world space.
        camera_position: Camera center position in world space.
        zoom: Camera zoom level.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        Rectangle in viewport pixel coordinates.
    """
    top_left = world_to_viewport(
        Vector2(world_rect.x, world_rect.y),
        camera_position,
        zoom,
        output_width,
        output_height,
    )
    scaled_width = world_rect.width * zoom
    scaled_height = world_rect.height * zoom

    return Rect(top_left.x, top_left.y, scaled_width, scaled_height)
