# PURPOSE: Port for image processing adapter operations

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class ImageProcessingAdapterProtocol(ABC):
    """Outbound port for image processing adapter operations."""

    @abstractmethod
    def load_image(self, path: str) -> ImageBufferVO: ...

    @abstractmethod
    def save_image(self, image: ImageBufferVO, path: str) -> None: ...

    @abstractmethod
    def composite_alpha(
        self, base: ImageBufferVO, overlay: ImageBufferVO, position: tuple[int, int]
    ) -> ImageBufferVO: ...
