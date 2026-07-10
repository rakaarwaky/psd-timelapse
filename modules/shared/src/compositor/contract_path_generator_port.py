# PURPOSE: Port for generating brush/drag paths

from abc import ABC, abstractmethod, abstractmethod


class PathGeneratorProtocol(ABC):
    """Outbound port for path generation operations."""

    @abstractmethod
    def __call__(self, bounds: tuple[int, int, int, int], duration: float, brush_size: int) -> list[tuple[float, float]]: ...
