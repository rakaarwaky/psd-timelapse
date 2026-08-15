"""
Purpose: Contract for a CPU/GPU compositing backend (resize, paste, alpha composite).
"""

from typing import Protocol, runtime_checkable

from ..common.taxonomy_common_vo import ColorTuple, ImageBufferVO, PixelDimension, ToggleVO, Vector2


@runtime_checkable
class CompositingBackend(Protocol):
    """Backend capable of basic image compositing operations."""

    def copy(self, image: ImageBufferVO) -> ImageBufferVO: ...

    def resize(self, image: ImageBufferVO, size: PixelDimension) -> ImageBufferVO: ...

    def paste(self, target: ImageBufferVO, source: ImageBufferVO, position: Vector2) -> None: ...

    def get_size(self, image: ImageBufferVO) -> PixelDimension: ...

    def is_rgba(self, image: ImageBufferVO) -> ToggleVO: ...

    def create_blank(
        self, size: PixelDimension, color: ColorTuple = ColorTuple()
    ) -> ImageBufferVO: ...

    def alpha_composite(self, base: ImageBufferVO, overlay: ImageBufferVO) -> ImageBufferVO: ...

    def to_device(self, image: ImageBufferVO) -> ImageBufferVO: ...
