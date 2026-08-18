from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping


class PhotoshopUIProtocol(Protocol):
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
