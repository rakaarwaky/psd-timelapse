"""
Purpose: Contract for a CPU/GPU compositing backend (resize, paste, alpha composite).
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..common.taxonomy_common_vo import ToggleVO, ImageBufferVO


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
