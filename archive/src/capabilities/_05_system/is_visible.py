"""
Module: is_visible.py

Tujuan:
    Layer bounds + visible rect → Boolean visibility check

Masalah:
    Visibility check must be fast for per-frame evaluation of many layers

Solusi:
    Fast rectangle intersection test for layer visibility determination
"""

from __future__ import annotations

from ..system_protocol import (
    Rect,
)


def is_visible(world_rect: Rect, visible_world_rect: Rect) -> bool:
    """
    Check if a world-space rectangle is visible in the viewport.

    Args:
        world_rect: Rectangle to check visibility for.
        visible_world_rect: The currently visible world-space rectangle.

    Returns:
        True if the rectangle intersects with the visible area.
    """
    return world_rect.intersects(visible_world_rect)
