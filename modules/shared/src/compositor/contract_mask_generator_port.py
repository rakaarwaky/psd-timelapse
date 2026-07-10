# PURPOSE: Port for generating reveal masks

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ImageBufferVO


class MaskGeneratorProtocol(ABC):
    """Outbound port for mask generation operations."""

    @abstractmethod
    def __call__(  # noqa: PLR0913
        self,
        layer_size: tuple[int, int],
        path: list[tuple[float, float]],
        progress: float,
        brush_size: int,
        blur_radius: int,
        layer_origin: tuple[int, int],
        image_processor: "ImageProcessorProtocol",
    ) -> ImageBufferVO: ...
