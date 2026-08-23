from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_entity import UIOverlayEntity
from modules.shared.src.compositor.taxonomy_compositor_vo import ScreenSpaceTransform


class InteractionUIProtocol(ABC):
    @abstractmethod
    def generate_interaction_ui(
        self,
        output_size: tuple[int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        texture_dir: Path,
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        screen_transform: ScreenSpaceTransform | None = None,
        overlays: Sequence[UIOverlayEntity] | None = None,
    ) -> Path:
        """Render one transparent cursor/brush result using the shared 9:16 transform."""
