"""
Module: generate_drag_path_protocol.py

Protocol for generating drag animation paths.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/generate_drag_path_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/generate_drag_path_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `GenerateDragPathProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/generate_drag_path_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol, runtime_checkable

from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Vector2,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.animation_path_value import (
    AnimationPath,
)


@runtime_checkable
class GenerateDragPathProtocol(Protocol):
    """Protocol for generating drag animation paths."""

    def __call__(
        self,
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
        **kwargs: Any,
    ) -> AnimationPath: ...
