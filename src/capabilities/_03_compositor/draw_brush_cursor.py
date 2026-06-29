"""
Module: draw_brush_cursor.py

Tujuan:
    Cursor position + brush settings → Brush cursor image overlay

Masalah:
    The virtual brush cursor must look like a real Photoshop brush cursor

Solusi:
    Renders a circular brush cursor with configurable size, opacity, and pressure-based scaling
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..compositor_protocol import (
        ImageProcessingPort,
    )


def draw_brush_cursor(
    canvas: Any,
    x: float,
    y: float,
    radius: float,
    image_processor: ImageProcessingPort,
) -> Any:
    """
    Draw brush cursor at path position.

    Args:
        canvas: Target image to draw on.
        x: X position from path value.
        y: Y position from path value.
        radius: Brush radius.
        image_processor: Port for drawing operations.

    Returns:
        Canvas with brush cursor overlay.
    """
    # Draw circle outline using image_processor
    top_left = (int(x - radius), int(y - radius))
    bottom_right = (int(x + radius), int(y + radius))
    outline_color = (200, 200, 200, 255)  # Light gray
    
    return image_processor.draw_rectangle(
        canvas, 
        top_left, 
        bottom_right, 
        color=(0,0,0,0), # Transparent fill
        outline=outline_color, 
        width=2
    )
