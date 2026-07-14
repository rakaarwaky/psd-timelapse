"""
Module: capabilities_cursor_overlay.py

Tujuan:
    Cursor overlay creation and mapping for frame composition

Masalah:
    Cursor overlay needs factory (CursorOverlay VO) and mapper (BrushCursorData → dict)

Solusi:
    Single module with both CursorOverlay factory and BrushCursorData mapper
"""

from __future__ import annotations

from typing import Tuple

from ..contract_rendering_protocol import BrushCursorData, CursorOverlay, CursorType


class CursorOverlayFactory:
    """Create CursorOverlay instances from parameters or taxonomy data."""

    @staticmethod
    def create(
        cursor_type: CursorType = CursorType.DEFAULT,
        position: Tuple[int, int] = (0, 0),
        color: str = "#FFFFFF",
        opacity: float = 0.8,
    ) -> CursorOverlay:
        """Create a configured CursorOverlay."""
        return CursorOverlay(
            cursor_type=cursor_type,
            position=position,
            color=color,
            opacity=opacity,
        )

    @staticmethod
    def from_brush_data(cursor: BrushCursorData) -> dict:
        """Convert BrushCursorData taxonomy to render-ready overlay dict."""
        return {
            "type": "cursor_overlay",
            "x": cursor.x,
            "y": cursor.y,
            "size": cursor.size,
            "pressure": getattr(cursor, "pressure", 1.0),
            "visible": True,
        }

    @staticmethod
    def is_visible(cursor: BrushCursorData) -> bool:
        """Check if cursor is within valid canvas area."""
        return cursor.x >= 0 and cursor.y >= 0
