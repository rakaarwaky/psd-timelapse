"""
Module: animate_brush_protocol.py

Protocol for executing brush animation logic.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/animate_brush_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/animate_brush_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `AnimateBrushProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/animate_brush_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AnimateBrushProtocol(Protocol):
    """Protocol for executing brush animation logic."""

    def __call__(self, *args: Any, **kwargs: Any) -> None: ...
