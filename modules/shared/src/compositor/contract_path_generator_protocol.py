# PURPOSE: Protocol for generating brush/drag paths

from typing import Any, Protocol


class PathGeneratorProtocol(Protocol):
    """What the path generator looks like to this module."""

    def __call__(self, bounds: Any, duration: float, brush_size: int) -> list[Any]: ...
