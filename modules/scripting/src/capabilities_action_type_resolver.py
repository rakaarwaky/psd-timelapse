"""
Module: get_alternating_action_type.py

Tujuan:
    Current action index + layer kind → Alternating action type (brush/drag)

Masalah:
    Repeating the same action type is visually monotonous

Solusi:
    Alternates between brush and drag actions based on index, overrides based on layer kind
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    RevealStyle,
)


def get_alternating_action_type(index: int) -> RevealStyle:
    """
    Get animation type based on index for alternating pattern.

    Pattern: DRAG, BRUSH, DRAG, BRUSH, ...

    Args:
        index: Layer index (0-based).

    Returns:
        RevealStyle.DRAG or RevealStyle.BRUSH
    """
    if index % 2 == 0:
        return RevealStyle.DRAG
    else:
        return RevealStyle.BRUSH
