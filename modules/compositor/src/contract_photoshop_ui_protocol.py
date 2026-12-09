"""Protocol for rendering a Photoshop-style UI shell frame."""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from PIL import Image

from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
)


class IPhotoshopUIProtocol(ABC):
    """Generate one transparent Photoshop shell frame."""

    @abstractmethod
    def generate_photoshop_ui(
        self,
        layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        frame_index: int,
        output_size: tuple[int, int],
        document_rect: CanvasRect,
        total_frames: int,
    ) -> tuple[Image.Image, Image.Image]:
        """Render one Photoshop shell from compositor layer state.

        Returns ``(shell, rows)``: the static chrome and the per-frame rows
        band.  The caller composites them (CPU: ``alpha_composite``;
        GPU: FBO blit + quad draw).
        """
        ...


__all__ = ["IPhotoshopUIProtocol"]
