"""Protocol for rendering a Photoshop-style UI shell frame."""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import CanvasRect


class PhotoshopUIProtocol(ABC):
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
    ) -> Image.Image:
        """Render one Photoshop shell from compositor layer state."""
        ...


__all__ = ["PhotoshopUIProtocol"]
