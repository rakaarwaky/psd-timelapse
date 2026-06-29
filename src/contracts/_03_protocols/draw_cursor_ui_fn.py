"""
Module: draw_cursor_ui_fn.py

Protocol for drawing cursor UI.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/draw_cursor_ui_fn` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/draw_cursor_ui_fn` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `DrawCursorUIFn` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/draw_cursor_ui_fn.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class DrawCursorUIFn(Protocol):
    def __call__(self, target: Any, x: float, y: float, r: float) -> None: ...
