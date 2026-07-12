# PURPOSE: Cursor handler (capabilities layer).
#
# Coordinates cursor entity creation and state updates.

from modules.shared.src.animator.contract_cursor_handler_protocol import CursorHandlerProtocol
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    BrushCursorEntityBase,
    BrushCursorState,
    DragCursorEntityBase,
    DragCursorState,
    WorldId,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_vo import CursorStyle


class CursorHandler(CursorHandlerProtocol):

    @staticmethod
    def create_cursor_entity(world_id: WorldId, **kwargs) -> object:
        """Factory: Create a cursor entity."""
        return BrushCursorEntity(world_id=world_id, **kwargs)

    @staticmethod
    def update_cursor_state(entity: object, state: object):
        """Update cursor state (dispatch to brush/drag)."""
        if hasattr(entity, "brush_type"):
            CursorHandler.update_brush_cursor(entity, state)
        else:
            CursorHandler.update_drag_cursor(entity, state)

    @staticmethod
    def validate_cursor_interaction(entity: object, action: object) -> bool:
        """Validate if cursor can perform action."""
        return True

    @staticmethod
    def update_brush_cursor(entity: BrushCursorEntityBase, state: BrushCursorState):
        """Update the state of a brush cursor entity."""
        ...

    @staticmethod
    def update_drag_cursor(entity: DragCursorEntityBase, state: DragCursorState):
        """Update the state of a drag cursor entity."""
        ...

    @staticmethod
    def set_cursor_style(style: CursorStyle):
        """Apply a visual style to the cursor."""
        return style
