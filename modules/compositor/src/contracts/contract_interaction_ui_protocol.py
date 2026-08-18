from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from modules.compositor.src.capabilities_canvas_mapping import (
    CanvasMapping,
    ScreenSpaceTransform,
)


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
        screen_transform: ScreenSpaceTransform | None = None,
    ) -> object:
        """Render one transparent cursor/brush result using the shared 9:16 transform."""
