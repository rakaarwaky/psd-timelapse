"""
Module: draw_cursor_icon_fn.py

Tujuan: Define protocol for icon-based cursor drawing operations.
Masalah: Need type-safe contract for cursor rendering without implementation coupling.
Solusi: Protocol with __call__ signature for PNG cursor drawing.

Protocol for drawing icon-based cursors (PNG).
"""

from typing import Any, Protocol


class DrawCursorIconFn(Protocol):
    def __call__(self, target: Any, x: float, y: float, cursor_type: str) -> None: ...
