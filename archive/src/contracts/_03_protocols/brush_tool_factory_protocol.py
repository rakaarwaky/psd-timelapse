"""
Module: brush_tool_factory_protocol.py

Protocol for creating brush tools.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/brush_tool_factory_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/brush_tool_factory_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `BrushToolFactoryProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/brush_tool_factory_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class BrushToolFactoryProtocol(Protocol):
    """What the brush tool factory looks like to this module."""

    def __call__(self, bounds: Any) -> Any: ...
