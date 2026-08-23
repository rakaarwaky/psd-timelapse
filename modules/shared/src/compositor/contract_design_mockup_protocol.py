from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneLayer,
    ScreenSpaceTransform,
)
from modules.shared.src.compositor.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)


class DesignMockupProtocol(ABC):
    @abstractmethod
    def infer_scene_space(
        self, layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]]
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Derive scene size and origin from extracted layer bounds."""

    @abstractmethod
    def map_layers(
        self,
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
    ) -> Sequence[SceneLayer]:
        """Create base scene layers from extracted mockup planes."""

    @abstractmethod
    def adaptive_safe_zone_transform(
        self,
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        document_safe_rect: tuple[float, float, float, float],
        document_viewport: tuple[float, float, float, float],
    ) -> ScreenSpaceTransform:
        """Fit the extracted mockup alpha silhouette inside the Photoshop safe area."""

    @abstractmethod
    def generate_design_mockup(
        self,
        base_layers: Sequence[SceneLayer],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: Sequence[Mapping[str, object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        canvas_size: tuple[int, int],
        texture_dir: Path,
        scene_origin: tuple[int, int],
        screen_transform: ScreenSpaceTransform,
        camera_state: CameraState,
        output_size: tuple[int, int],
        document_rect: tuple[int, int, int, int],
        mapping: CanvasMapping | None = None,
    ) -> Sequence[SceneLayer]:
        """Build ordered, scaled, anchored, independent design mockup planes for one frame."""
