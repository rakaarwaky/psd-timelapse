"""
Module: capabilities_cursor_overlay.py

Purpose: Cursor overlay creation, mapping, and rendering for frame composition.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Tuple

from ..contract_rendering_protocol import BrushCursorData, CursorOverlay, CursorType

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    DragCursorEntity,
)
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D as Vector2

if TYPE_CHECKING:
    from modules.shared.src.common.contract_adapter_port import ImageProcessingPort


class CursorOverlayFactory:
    """Create CursorOverlay instances from parameters or taxonomy data."""

    @staticmethod
    def create(
        cursor_type: CursorType = CursorType.DEFAULT,
        position: Tuple[int, int] = (0, 0),
        color: str = "#FFFFFF",
        opacity: float = 0.8,
    ) -> CursorOverlay:
        """Create a configured CursorOverlay."""
        return CursorOverlay(
            cursor_type=cursor_type,
            position=position,
            color=color,
            opacity=opacity,
        )

    @staticmethod
    def from_brush_data(cursor: BrushCursorData) -> dict:
        """Convert BrushCursorData taxonomy to render-ready overlay dict."""
        return {
            "type": "cursor_overlay",
            "x": cursor.x,
            "y": cursor.y,
            "size": cursor.size,
            "pressure": getattr(cursor, "pressure", 1.0),
            "visible": True,
        }

    @staticmethod
    def is_visible(cursor: BrushCursorData) -> bool:
        """Check if cursor is within valid canvas area."""
        return cursor.x >= 0 and cursor.y >= 0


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
                return drag_cursor.render(image, image_processor)
        elif brush_cursor:
            brush_cursor.position = cursor_data.position
            brush_cursor.radius = cursor_data.size / 2
            return brush_cursor.render(image, image_processor)
        return image


# ── UILayerListBuilder (merged from capabilities_ui_helper) ──────────


class UILayerListBuilder:
    """Build layer info lists for UI panel display."""

    @staticmethod
    def build(world: Any) -> list[dict[str, Any]]:
        """Build layer info list for UI panel display."""
        if not world:
            return []
        layers = []
        for layer in world.scene.calculate_iterate_visible():
            layers.append({
                "name": layer.name,
                "visible": layer.visible,
                "locked": layer.name.lower() == "background",
            })
        return layers


def build_ui_layer_list(world: Any) -> list[dict[str, Any]]:
    """Backward-compatible wrapper."""
    return UILayerListBuilder.build(world)
    for layer in world.scene.calculate_iterate_visible():
        layers.append(
            {
                "name": layer.name,
                "visible": layer.visible,
                "locked": layer.name.lower() == "background",  # Background = locked
            }
        )
    return layers
