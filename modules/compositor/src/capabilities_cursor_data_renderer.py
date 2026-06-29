"""
Module: render_cursor_data.py

Tujuan:
    Frame state → Cursor rendering data (position, type, pressure)

Masalah:
    Cursor rendering needs pre-computed data from animation state

Solusi:
    Extracts cursor position, type, and pressure from frame animation state
"""

from typing import Any

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    BrushCursorEntity,
    DragCursorEntity,
    BrushCursorData,
    ImageProcessingPort,
)


def render_cursor_data(
    image: Any,
    cursor_data: BrushCursorData,
    image_processor: ImageProcessingPort,
    brush_cursor: BrushCursorEntity | None = None,
    drag_cursor: DragCursorEntity | None = None,
) -> Any:
    """
    Render cursor UI based on the unified BrushCursorData.

    Selects between Brush and Drag cursor entities based on action_type.
    Procedural rendering (circles, outlines) using entities.
    """
    if not cursor_data.visible:
        return image

    action_type = str(cursor_data.action_type) if cursor_data.action_type else ""

    if "DRAG" in action_type:
        if drag_cursor:
            drag_cursor.position = cursor_data.position
            return drag_cursor.render(image, image_processor)  # type: ignore[arg-type]
    elif brush_cursor:
        brush_cursor.position = cursor_data.position
        brush_cursor.radius = cursor_data.size / 2
        return brush_cursor.render(image, image_processor)  # type: ignore[arg-type]

    return image
