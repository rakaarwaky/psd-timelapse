"""
Module: draw_drag_cursor.py

Tujuan:
    Cursor position + drag state → Drag cursor image overlay

Masalah:
    Drag operations need a hand/move cursor, not a brush cursor

Solusi:
    Renders a move cursor icon at the current drag position
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any


from src.core._02_capabilities._03_compositor.compositor_protocol import (
    DragCursorEntity,
    Vector2D as Vector2,
)

if TYPE_CHECKING:
    from ..compositor_protocol import (
        ImageProcessingPort,
    )


def draw_drag_cursor(
    canvas: Any,
    x: float,
    y: float,
    image_processor: ImageProcessingPort,
    cursor_image: Any = None,
) -> Any:
    """
    Draw drag cursor at path position using DragCursorEntity.

    Args:
        canvas: Target image to draw on.
        x: X position from path value.
        y: Y position from path value.
        image_processor: Port for drawing operations.
        cursor_image: Optional pre-loaded cursor image.

    Returns:
        Canvas with drag cursor overlay.
    """
    cursor = DragCursorEntity(
        position=Vector2(x, y),
        visible=True,
        cursor_image=cursor_image,
    )
    return cursor.render(canvas, image_processor)
