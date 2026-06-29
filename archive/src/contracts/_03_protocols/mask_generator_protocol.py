"""
Module: mask_generator_protocol.py

Protocol for generating masks.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/mask_generator_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/mask_generator_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `MaskGeneratorProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/mask_generator_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class MaskGeneratorProtocol(Protocol):
    """What the mask generator looks like to this module."""

    def __call__(  # noqa: PLR0913
        self,
        layer_size: tuple[Any, ...],
        path: Any,
        progress: float,
        brush_size: int,
        blur_radius: int,
        layer_origin: Any,
        image_processor: Any,
    ) -> Any: ...
