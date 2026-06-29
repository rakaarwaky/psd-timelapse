"""
Module: update_drag_action.py

Tujuan:
    Current state + drag progress → Updated LayerAnimState for drag frame

Masalah:
    Drag animation must update position along Bézier path with easing per frame

Solusi:
    Updates LayerAnimState: interpolates position along drag path, applies easing curve, updates cursor
"""

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    LayerAnimState,
    RevealStyle,
    Vector2,
)


def update_drag_action(  # noqa: PLR0913
    state: LayerAnimState,
    action: Any,
    eased: float,
    progress: float,
    viewport_width: int,
    viewport_height: int,
    animate_drag_fn: Any,
    generate_drag_path_fn: Any | None,
) -> Vector2 | None:
    """
    Execute DRAG animation update on layer state.

    Args:
        state: Layer animation state to update
        action: Action with target_position
        eased: Eased progress value
        progress: Raw progress value
        viewport_width: Viewport width
        viewport_height: Viewport height
        animate_drag_fn: Injected drag animation function
        generate_drag_path_fn: Injected path generation function

    Returns:
        Updated cursor position or None
    """
    # Set action type for compositor cursor selection
    state.active_action_type = RevealStyle.DRAG

    # Validate strategy is injected
    if animate_drag_fn is None:
        raise ValueError("animate_drag strategy must be injected via constructor")

    # Determine direction from SmartAction or Aspect Ratio
    direction = _determine_drag_direction(state, action)

    # Generate path if not already set (Orchestration: inject tools)
    if not state.path and generate_drag_path_fn:
        state.path = generate_drag_path_fn(
            action.target_position,
            viewport_width,
            viewport_height,
            direction=direction,
            start_position=state.position,
        )

    animate_drag_fn(
        state,
        action.target_position,
        eased,
        progress,
        viewport_width,
        viewport_height,
        direction=direction,
    )

    # Update Cursor to match dragged item
    return state.position


def _determine_drag_direction(state: LayerAnimState, action: Any) -> str:
    """Determine drag direction from action or aspect ratio."""
    direction = "auto"

    if hasattr(action, "path_direction"):
        p_dir = str(action.path_direction)
        if "vertical" in p_dir.lower():
            direction = "top"
        elif "horizontal" in p_dir.lower():
            direction = "left"

    # If still auto, use Inverted Aspect Ratio Logic
    if direction == "auto":
        is_horizontal_shape = state.bounds.width >= state.bounds.height
        if is_horizontal_shape:
            direction = "top"
        else:
            direction = "left"

    return direction
