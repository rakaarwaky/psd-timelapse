"""
Module: capabilities_cursor_data_renderer.py

Tujuan:
    Frame state → Cursor rendering (brush, drag, data-driven)

Masalah:
    Cursor rendering needs pre-computed data from animation state

Solusi:
    CursorRenderer class with brush/drag drawing and data-driven rendering
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    BrushCursorData,
    DragCursorEntity,
)
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D as Vector2

if TYPE_CHECKING:
    from modules.shared.src.common.contract_adapter_port import ImageProcessingPort


class CursorRenderer:
    """Cursor rendering: brush, drag, and data-driven dispatch."""

    @staticmethod
    def draw_brush_cursor(
        canvas: Any, x: float, y: float, radius: float, image_processor: ImageProcessingPort,
    ) -> Any:
        """Draw brush cursor outline at position."""
        top_left = (int(x - radius), int(y - radius))
        bottom_right = (int(x + radius), int(y + radius))
        return image_processor.draw_rectangle(
            canvas, top_left, bottom_right,
            color=(0, 0, 0, 0), outline=(200, 200, 200, 255), width=2,
        )

    @staticmethod
    def draw_drag_cursor(
        canvas: Any, x: float, y: float, image_processor: ImageProcessingPort,
        cursor_image: Any = None,
    ) -> Any:
        """Draw drag/move cursor at position."""
        cursor = DragCursorEntity(position=Vector2(x, y), visible=True, cursor_image=cursor_image)
        return cursor.render(canvas, image_processor)

    @staticmethod
    def render_cursor_data(
        image: Any, cursor_data: BrushCursorData, image_processor: ImageProcessingPort,
        brush_cursor: BrushCursorEntity | None = None,
        drag_cursor: DragCursorEntity | None = None,
    ) -> Any:
        """Render cursor UI based on the unified BrushCursorData."""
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


# Re-export for backward compatibility
def draw_brush_cursor(canvas: Any, x: float, y: float, radius: float, image_processor: Any) -> Any:
    return CursorRenderer.draw_brush_cursor(canvas, x, y, radius, image_processor)


def draw_drag_cursor(canvas: Any, x: float, y: float, image_processor: Any, cursor_image: Any = None) -> Any:
    return CursorRenderer.draw_drag_cursor(canvas, x, y, image_processor, cursor_image)


def render_cursor_data(image: Any, cursor_data: Any, image_processor: Any, **kwargs: Any) -> Any:
    return CursorRenderer.render_cursor_data(image, cursor_data, image_processor, **kwargs)
