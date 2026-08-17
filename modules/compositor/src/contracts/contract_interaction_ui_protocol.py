from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping


class InteractionUIProtocol(Protocol):
    def render_frame(
        self,
        output_size: tuple[int, int],
        mapping: CanvasMapping,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        texture_dir: Path,
    ) -> object:
        """Render one transparent cursor/brush interaction result."""
