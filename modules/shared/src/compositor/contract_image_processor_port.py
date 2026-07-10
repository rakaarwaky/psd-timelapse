# PURPOSE: Port for image processing operations

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class ImageProcessorProtocol(ABC):
    """Outbound port for image processor operations."""

    @abstractmethod
    def apply_mask(self, image: ImageBufferVO, mask: ImageBufferVO) -> ImageBufferVO: ...

    @abstractmethod
    def create_empty_image(
        self,
        width: int,
        height: int,
        color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0),
        mode: str = "RGBA",
    ) -> ImageBufferVO: ...

    @abstractmethod
    def paste_image(
        self,
        target: ImageBufferVO,
        source: ImageBufferVO,
        position: tuple[int, int],
        use_alpha: bool = True,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def draw_rectangle(
        self,
        image: ImageBufferVO,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def draw_ellipse(
        self, image: ImageBufferVO, bbox: tuple[float, float, float, float], fill: tuple[int, ...]
    ) -> ImageBufferVO: ...

    @abstractmethod
    def draw_ellipse_outline(
        self,
        image: ImageBufferVO,
        bbox: tuple[float, float, float, float],
        color: tuple[int, ...],
        width: int = 1,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def composite(self, background: ImageBufferVO, foreground: ImageBufferVO) -> ImageBufferVO: ...

    @abstractmethod
    def get_size(self, image: ImageBufferVO) -> tuple[int, int]: ...

    @abstractmethod
    def copy_image(self, image: ImageBufferVO) -> ImageBufferVO: ...
