"""
Module: cursor_overlay_module.py

Tujuan:
    Frame + cursor state → Frame with cursor overlay

Masalah:
    Need to render the virtual cursor on top of the composited frame

Solusi:
    Service that renders the appropriate cursor sprite at the correct frame position
"""

from typing import Tuple

from ..contract_rendering_protocol import CursorOverlay, CursorType


def create_cursor_overlay(
    cursor_type: CursorType = CursorType.DEFAULT,
    position: Tuple[int, int] = (0, 0),
    color: str = "#FFFFFF",
    opacity: float = 0.8,
) -> CursorOverlay:
    """
    Factory function to create a configured CursorOverlay.

    Args:
        cursor_type: Type of cursor to display
        position: Initial (x, y) position
        color: Cursor color in hex format
        opacity: Cursor opacity (0.0 to 1.0)

    Returns:
        Configured CursorOverlay instance
    """
    return CursorOverlay(
        cursor_type=cursor_type,
        position=position,
        color=color,
        opacity=opacity,
    )


def _exports():
    return ["CursorOverlay", "CursorType", "create_cursor_overlay"]


__all__ = _exports()
