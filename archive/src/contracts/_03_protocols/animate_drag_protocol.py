"""
Module: animate_drag_protocol.py

Protocol for executing drag animation logic.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/animate_drag_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/animate_drag_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `AnimateDragProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/animate_drag_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AnimateDragProtocol(Protocol):
    """Protocol for executing drag animation logic."""

    def __call__(self, *args: Any, **kwargs: Any) -> None: ...
