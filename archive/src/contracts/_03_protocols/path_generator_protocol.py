"""
Module: path_generator_protocol.py

Protocol for generating paths.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/path_generator_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/path_generator_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `PathGeneratorProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/path_generator_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class PathGeneratorProtocol(Protocol):
    """What the path generator looks like to this module."""

    def __call__(self, bounds: Any, duration: float, brush_size: int) -> list[Any]: ...
