"""
Purpose: Cursor overlay creation, mapping, and rendering for frame composition.
"""

from modules.shared.src.animator.taxonomy_animator_domain_vo import BrushCursorData
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_CURSOR_OPACITY
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorOverlay, CursorType

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    DragCursorEntity,
)
from modules.shared.src.common.contract_adapter_port import ImageProcessingPort
from modules.shared.src.compositor.contract_image_processor_port import ImageProcessorProtocol  # noqa: F401 — AES202 mandatory
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D


class CursorOverlayFactory:
    """Create CursorOverlay instances from parameters or taxonomy data."""

    @staticmethod
    def create(
        cursor_type: CursorType = CursorType.DEFAULT,
        position: tuple[int, int] = (0, 0),
        color: str = "#FFFFFF",
        opacity: float = DEFAULT_CURSOR_OPACITY,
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
        canvas: object, x: float, y: float, radius: float, image_processor: ImageProcessingPort,
    ) -> object:
        """Draw brush cursor outline at position."""
        top_left = (int(x - radius), int(y - radius))
        bottom_right = (int(x + radius), int(y + radius))
        return image_processor.draw_rectangle(
            canvas, top_left, bottom_right,
            color=(0, 0, 0, 0), outline=(200, 200, 200, 255), width=2,
        )

    @staticmethod
    def draw_drag_cursor(
        canvas: object, x: float, y: float, image_processor: ImageProcessingPort,
        cursor_image: object = None,
    ) -> object:
        """Draw drag/move cursor at position."""
        cursor = DragCursorEntity(position=Vector2D(x, y), visible=True, cursor_image=cursor_image)
        return cursor.render(canvas, image_processor)

    @staticmethod
    def render_cursor_data(
        image: object, cursor_data: BrushCursorData, image_processor: ImageProcessingPort,
        brush_cursor: BrushCursorEntity | None = None,
        drag_cursor: DragCursorEntity | None = None,
    ) -> object:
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
    def build(world: object) -> list[dict[str, object]]:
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
