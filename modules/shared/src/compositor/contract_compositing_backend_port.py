"""
Purpose: Contract for a CPU/GPU compositing backend (resize, paste, alpha composite).
"""

from typing import Protocol, runtime_checkable

from ..common.taxonomy_common_vo import ToggleVO, ImageBufferVO


@runtime_checkable
class CompositingBackend(Protocol):
    """Backend capable of basic image compositing operations."""

    def copy(self, image: ImageBufferVO) -> ImageBufferVO: ...

    def resize(self, image: ImageBufferVO, width: int, height: int) -> ImageBufferVO: ...

    def paste(self, target: ImageBufferVO, source: ImageBufferVO, x: int, y: int) -> None: ...

    def get_size(self, image: ImageBufferVO) -> tuple[int, int]: ...

    def is_rgba(self, image: ImageBufferVO) -> ToggleVO: ...

    def create_blank(self, width: int, height: int, r: int = 0, g: int = 0, b: int = 0, a: int = 0) -> ImageBufferVO: ...

    def alpha_composite(self, base: ImageBufferVO, overlay: ImageBufferVO) -> ImageBufferVO: ...

    def to_device(self, image: ImageBufferVO) -> ImageBufferVO: ...
