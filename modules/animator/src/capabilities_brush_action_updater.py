"""
Module: update_brush_action.py

Tujuan:
    Current state + brush progress → Updated LayerAnimState for brush frame

Masalah:
    Brush reveal must progressively update mask, opacity, and cursor position per frame

Solusi:
    Updates LayerAnimState: advances mask_progress, ramps opacity, moves cursor along brush path
"""

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    LayerAnimState,
    RevealStyle,
)


def update_brush_action(
    state: LayerAnimState,
    action: Any,
    progress: float,
    animate_brush_fn: Any,
) -> None:
    """
    Execute BRUSH animation update on layer state.

    Args:
        state: Layer animation state to update
        action: Action with optional brush_tool
        progress: Raw progress value
        animate_brush_fn: Injected brush animation function
    """
    # Set action type for compositor cursor selection
    state.active_action_type = RevealStyle.BRUSH

    # Validate strategy is injected
    if animate_brush_fn is None:
        raise ValueError("animate_brush strategy must be injected via constructor")

    # Get BrushTool from Action or Config
    brush_tool = None
    if hasattr(action, "brush_tool") and action.brush_tool:
        brush_tool = action.brush_tool

    animate_brush_fn(state, progress, brush_tool=brush_tool, easing=action.easing)

    # Set direction from SmartAction if available
    if hasattr(action, "path_direction"):
        direction = (
            action.path_direction.value
            if hasattr(action.path_direction, "value")
            else str(action.path_direction)
        )
        state.reveal_direction = direction
    else:
        state.reveal_direction = "horizontal"
