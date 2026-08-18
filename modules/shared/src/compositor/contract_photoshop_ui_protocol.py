from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_canvas_mapping_vo import CanvasMapping


class PhotoshopUIProtocol(ABC):
    @abstractmethod
    def render_frame(
        self,
        output_size: tuple[int, int],
        mapping: CanvasMapping,
        layer_order: Sequence[str],
        active_layer_id: str | None,
        frame_index: int,
        asset_dir: Path,
        metadata: Mapping[str, object],
    ) -> object:
        """Render one transparent Photoshop shell result."""
