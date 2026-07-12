# PURPOSE: Cursor orchestrator (agent layer).
#
# Coordinates cursor entity creation and state updates.

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    BrushCursorEntityBase,
    BrushCursorState,
    DragCursorEntityBase,
    DragCursorState,
    WorldId,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_vo import CursorStyle


class CursorOrchestrator(AnimatorAggregate):

    def orchestrate(self, animator, *args, **kwargs):
        """Implement aggregate contract."""
        ...

    @staticmethod
    def create_cursor_entity(world_id: WorldId, **kwargs) -> object:
        """Factory: Create a cursor entity."""
        return BrushCursorEntity(world_id=world_id, **kwargs)

    @staticmethod
    def update_cursor_state(entity: object, state: object):
        """Update cursor state (dispatch to brush/drag)."""
        if hasattr(entity, "brush_type"):
            CursorOrchestrator.update_brush_cursor(entity, state)
        else:
            CursorOrchestrator.update_drag_cursor(entity, state)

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
