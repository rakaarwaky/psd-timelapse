"""
Module: brush_cursor_pos_fn.py

Protocol for getting brush cursor position.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/brush_cursor_pos_fn` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/brush_cursor_pos_fn` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `BrushCursorPosFn` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/brush_cursor_pos_fn.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class BrushCursorPosFn(Protocol):
    def __call__(
        self, w: float, h: float, progress: float
    ) -> tuple[float, float, float]: ...
