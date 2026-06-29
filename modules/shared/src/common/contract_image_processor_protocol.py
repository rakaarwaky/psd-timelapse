# PURPOSE: Protocol for image processing operations

from typing import Any, Protocol


class ImageProcessorProtocol(Protocol):
    """What the image processor looks like to this module."""

    def apply_mask(self, image: Any, mask: Any) -> Any: ...

    def create_empty_image(
        self,
        width: int,
        height: int,
        color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0),
        mode: str = "RGBA",
    ) -> Any: ...

    def paste_image(
        self,
        target: Any,
        source: Any,
        position: tuple[int, int],
        use_alpha: bool = True,
    ) -> Any: ...

    def draw_rectangle(
        self,
        image: Any,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> Any: ...

    def draw_ellipse(
        self, image: Any, bbox: tuple[float, float, float, float], fill: tuple[int, ...]
    ) -> Any: ...

    def draw_ellipse_outline(
        self,
        image: Any,
        bbox: tuple[float, float, float, float],
        color: tuple[int, ...],
        width: int = 1,
    ) -> Any: ...

    def composite(self, background: Any, foreground: Any) -> Any: ...

    def get_size(self, image: Any) -> tuple[int, int]: ...

    def copy_image(self, image: Any) -> Any: ...
