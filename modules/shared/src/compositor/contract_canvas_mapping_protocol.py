from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
)


class ICanvasMappingProtocol(ABC):
    @abstractmethod
    def build_canvas_mapping(
        self,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: CanvasRect | None = None,
    ) -> CanvasMapping:
        """Create the shared 9:16 mapping for one compositor run."""
