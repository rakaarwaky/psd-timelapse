"""
Module: service_animator_update.py

Tujuan:
    Menyediakan service helper untuk mengupdate animasi setelah drag-and-drop dalam skenario s16.

Masalah:
    Update animasi post-drag yang salah menyebabkan transisi yang tidak smooth atau layer overlap.

Solusi:
    Service helper yang mengaplikasikan timeline reorder ke animator state dan mengembalikan state yang updated.
"""

from tests._00_foundation.domain_imports import (
    AnimatorAgent,
    EasingCurve,
    EasingType,
    TimelineEntity,
    Vector2,
)


def update_animation_state(
    time: float, timeline: TimelineEntity, animator: AnimatorAgent
) -> None:
    """Update animator state based on timeline with eased interpolation."""
    for action in timeline.actions:
        # Visibility check
        state = animator.get_layer_state(action.layer_id)
        if time >= action.start_time:
            state.visible = True
            # STRICT LOCK: Force opacity to 1.0 always as per user request
            state.opacity = 1.0

        # Interpolation with EASING
        end_time = action.start_time + action.duration
        if action.start_time <= time <= end_time:
            p = (time - action.start_time) / action.duration
            # Apply ease-in-out cubic for smooth motion
            eased_p = _ease_in_out_cubic(p)
            _apply_action(animator, action, eased_p)
        elif time > end_time:
            _apply_action(animator, action, 1.0)


def _ease_in_out_cubic(t: float) -> float:
    """Smooth ease-in-out cubic curve: starts slow, speeds up, slows down."""
    if t < 0.5:
        return 4 * t * t * t
    else:
        return 1 - pow(-2 * t + 2, 3) / 2


# Cache initial positions per layer to avoid re-reading after mutation
_initial_positions: dict[str, tuple[float, float]] = {}


def _apply_action(animator, action, progress: float):
    target_id = getattr(
        action,
        "target_id",
        getattr(action, "layer_id", getattr(action, "entity_id", None)),
    )
    if not target_id:
        return

    state = animator.get_layer_state(target_id)
    if not state:
        return

    target_pos = getattr(
        action, "target_position", getattr(action, "target_value", None)
    )
    if target_pos:
        key = str(target_id)
        if key not in _initial_positions:
            _initial_positions[key] = (state.position.x, state.position.y)

        init_x, init_y = _initial_positions[key]
        new_x = init_x + (target_pos.x - init_x) * progress
        new_y = init_y + (target_pos.y - init_y) * progress
        state.position = Vector2(new_x, new_y)

    animator._set_layer_state(target_id, state)
