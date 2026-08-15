"""
Purpose: Cursor overlay creation, mapping, rendering, and UI layer list building.
"""

from modules.shared.src.animator.taxonomy_animator_domain_vo import BrushCursorData
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_CURSOR_OPACITY
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorOverlay, CursorType
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    DragCursorEntity,
)
from modules.shared.src.common.contract_adapter_protocol import ImageProcessingPort
from modules.shared.src.compositor.contract_cursor_overlay_protocol import CursorOverlayProtocol
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D


class CursorRenderer(CursorOverlayProtocol):
    """Cursor overlay: creation, mapping, rendering, and UI layer list."""

    # [Public] Create overlay
    @staticmethod
    def create(
        cursor_type: CursorType = CursorType.DEFAULT,
        position: tuple[int, int] = (0, 0),
        color: str = "#FFFFFF",
        opacity: float = DEFAULT_CURSOR_OPACITY,
    ) -> CursorOverlay:
        return CursorOverlay(cursor_type=cursor_type, position=position, color=color, opacity=opacity)

    # [Public] Render brush/drag cursors
    @staticmethod
    def draw_brush_cursor(canvas: object, x: float, y: float, radius: float, image_processor: ImageProcessingPort) -> object:
        top_left = (int(x - radius), int(y - radius))
        bottom_right = (int(x + radius), int(y + radius))
        return image_processor.draw_rectangle(canvas, top_left, bottom_right, color=(0, 0, 0, 0), outline=(200, 200, 200, 255), width=2)

    @staticmethod
    def draw_drag_cursor(canvas: object, x: float, y: float, image_processor: ImageProcessingPort, cursor_image: object = None) -> object:
        cursor = DragCursorEntity(position=Vector2D(x, y), visible=True, cursor_image=cursor_image)
        return cursor.render(canvas, image_processor)

    @staticmethod
    def render_cursor_data(image: object, cursor_data: BrushCursorData, image_processor: ImageProcessingPort, brush_cursor: BrushCursorEntity | None = None, drag_cursor: DragCursorEntity | None = None) -> object:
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

    # [Helper] Map brush data to overlay dict
    @staticmethod
    def from_brush_data(cursor: BrushCursorData) -> dict:
        return {"type": "cursor_overlay", "x": cursor.x, "y": cursor.y, "size": cursor.size, "pressure": getattr(cursor, "pressure", 1.0), "visible": True}

    # [Helper] Check cursor visibility
    @staticmethod
    def is_visible(cursor: BrushCursorData) -> bool:
        return cursor.x >= 0 and cursor.y >= 0

    # [Utility] Build UI layer list
    @staticmethod
    def build_ui_layer_list(world: object) -> list[dict[str, object]]:
        if not world:
            return []
        return [{"name": layer.name, "visible": layer.visible, "locked": layer.name.lower() == "background"} for layer in world.scene.calculate_iterate_visible()]
