"""
Module: map_cursor_overlay.py

Tujuan:
    Menentukan payload visual cursor untuk overlay timeline.

Masalah:
    Overlay cursor belum memiliki kontrak data tersentral yang memakai
    BrushCursorData taxonomy.

Solusi:
    CursorOverlayMapper mengonsumsi BrushCursorData dari taxonomy
    untuk menghasilkan data overlay cursor yang siap di-render.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    BrushCursorData,
)


def create_cursor_overlay(cursor: BrushCursorData) -> dict:
    """
    Konversi BrushCursorData taxonomy menjadi render-ready overlay dict.
    """
    return {
        "type": "cursor_overlay",
        "x": cursor.x,
        "y": cursor.y,
        "size": cursor.size,
        "pressure": getattr(cursor, "pressure", 1.0),
        "visible": True,
    }


def is_cursor_visible(cursor: BrushCursorData) -> bool:
    """Periksa apakah cursor berada dalam area canvas yang valid."""
    return cursor.x >= 0 and cursor.y >= 0


__all__ = ["create_cursor_overlay", "is_cursor_visible"]
