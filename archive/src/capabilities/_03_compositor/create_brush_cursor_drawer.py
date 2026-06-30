"""
Module: create_brush_cursor_drawer.py

Tujuan:
    Brush config → Configured cursor drawer function

Masalah:
    Cursor drawing logic needs to be configurable per-brush without recreating the renderer

Solusi:
    Factory that creates a cursor drawer function with pre-baked brush size, color, and shape
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._03_compositor._06_cursor.draw_brush_cursor import (
    draw_brush_cursor,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        ImageProcessingPort,
    )


def create_brush_cursor_drawer(
    image_processor: ImageProcessingPort,
) -> Callable[[Any, float, float, float], Any]:
    """
    Factory to create a brush cursor drawing function.

    This creates a closure that matches the signature expected by
    psd_composition_module (target, x, y, radius).

    Args:
        image_processor: Port for drawing operations.

    Returns:
        Callable that draws brush cursor on target image.
    """

    def drawer(target: Any, x: float, y: float, radius: float) -> Any:
        """Draw brush cursor at position."""
        return draw_brush_cursor(target, x, y, radius, image_processor)

    return drawer
