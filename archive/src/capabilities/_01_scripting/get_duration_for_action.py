"""
Module: get_duration_for_action.py

Tujuan:
    Action type + layer complexity → Duration in frames for this action

Masalah:
    Brush reveals need more frames than drag repositions; complexity affects both

Solusi:
    Lookup table mapping action type × complexity level to frame count
"""

from __future__ import annotations

from ..scripting_protocol import (
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    RevealStyle as ActionType,
)


def get_duration_for_action(action_type: ActionType) -> float:
    """Get animation duration for action type."""
    if action_type == ActionType.DRAG:
        return DRAG_DURATION
    elif action_type == ActionType.BRUSH:
        return BRUSH_DURATION
    return FADE_DURATION
