"""
Module: service_animator_update.py

Tujuan:
    Menyediakan service helper untuk mengupdate animasi state dalam skenario compositing s08.

Masalah:
    Update animasi antar frame adalah bagian kritis dari pipeline; tanpa isolasi, error bisa propagate ke compositor.

Solusi:
    Service helper yang mengaplikasikan satu step animasi dan mengembalikan render state yang terupdate.
"""

from tests._00_foundation.domain_imports import ActionType, Vector2


def update_animations_for_frame(timeline, anim_controller, current_time: float):
    """Update animation states for the current frame."""
    for action in timeline.actions:
        if current_time >= action.start_time:
            end_time = action.start_time + action.duration
            if current_time <= end_time:
                progress = (current_time - action.start_time) / action.duration
                _apply_action(anim_controller, action, progress)
            elif current_time > end_time:
                _apply_action(anim_controller, action, 1.0)


# Cache initial positions per layer to avoid re-reading after mutation
_initial_positions: dict[str, tuple[float, float]] = {}


def _apply_action(anim_controller, action, progress: float):
    layer_id = getattr(
        action,
        "target_id",
        getattr(action, "layer_id", getattr(action, "entity_id", None)),
    )
    if not layer_id:
        return

    state = anim_controller.get_layer_state(layer_id)
    if not state:
        return

    action_type = getattr(action, "type", getattr(action, "action_type", None))

    if action_type == ActionType.DRAG:
        target_pos = getattr(
            action, "target_position", getattr(action, "target_value", None)
        )
        if target_pos:
            key = str(layer_id)
            if key not in _initial_positions:
                _initial_positions[key] = (state.position.x, state.position.y)

            init_x, init_y = _initial_positions[key]
            new_x = init_x + (target_pos.x - init_x) * progress
            new_y = init_y + (target_pos.y - init_y) * progress
            state.position = Vector2(new_x, new_y)

    elif action_type == ActionType.BRUSH:
        state.reveal_progress.value = progress
        state.visible = True
        state.opacity.value = 1.0
        if hasattr(state, "brush_position"):
            state.brush_position = Vector2(540, 540)

    anim_controller._set_layer_state(layer_id, state)
