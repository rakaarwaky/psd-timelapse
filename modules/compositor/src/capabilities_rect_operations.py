"""
Tujuan: Menyediakan factory rect pada capability compositor.
Masalah: Factory rect berada di taxonomy dan rawan dipakai sebagai logic runtime lintas capability.
Solusi: Menyediakan operasi factory rect di capability agar callsite operasi komposisi tidak bergantung helper runtime taxonomy.
"""

from __future__ import annotations

from src.core._01_taxonomy._01_value_objects._01_geometry.rect_value import Rect2D


def rect(x: float = 0.0, y: float = 0.0, w: float = 0.0, h: float = 0.0) -> Rect2D:
    """Convenience factory for Rect2D."""
    return Rect2D(x, y, w, h)


__all__ = ["rect"]
