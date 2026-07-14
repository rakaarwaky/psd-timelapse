"""
Module: contract_compositing_backend_port.py

Tujuan:
    Contract for a CPU/GPU compositing backend (resize, paste, alpha composite).

Masalah:
    The legacy `src.core...graphics.compositing_backend` port was deleted in the
    refactor; the Pillow/CuPy backend adapters need a stable interface.

Solusi:
    Define `CompositingBackend` as a Protocol in the compositor domain matching
    the method set implemented by `CpuBackendAdapter` / `GpuBackendAdapter`.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class CompositingBackend(Protocol):
    """Backend capable of basic image compositing operations."""

    def copy(self, image: Any) -> Any:
        ...

    def resize(self, image: Any, size: tuple[int, int]) -> Any:
        ...

    def paste(self, target: Any, source: Any, pos: tuple[int, int]) -> None:
        ...

    def get_size(self, image: Any) -> tuple[int, int]:
        ...

    def is_rgba(self, image: Any) -> bool:
        ...

    def create_blank(
        self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)
    ) -> Any:
        ...

    def alpha_composite(self, base: Any, overlay: Any) -> Any:
        ...

    def to_device(self, image: Any) -> Any:
        ...
