# PURPOSE: Protocol for generating reveal masks

from typing import Any, Protocol


class MaskGeneratorProtocol(Protocol):
    """What the mask generator looks like to this module."""

    def __call__(  # noqa: PLR0913
        self,
        layer_size: tuple[Any, ...],
        path: Any,
        progress: float,
        brush_size: int,
        blur_radius: int,
        layer_origin: Any,
        image_processor: Any,
    ) -> Any: ...
