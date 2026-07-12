"""
Module: domain_cursor_state.py

Tujuan:
    Mendefinisikan domain object CursorState yang merepresentasikan posisi render cursor dalam compositing.

Masalah:
    CursorState bukan entity production; membuat domain object test-only memisahkan concern.

Solusi:
    Dataclass sederhana dengan field frame_index dan timestamp, digunakan sebagai test fixture.
"""


class SimpleCursorState:
    """Simple cursor state holder for dynamic cursor rendering."""

    def __init__(self, pos):
        self.position = pos
