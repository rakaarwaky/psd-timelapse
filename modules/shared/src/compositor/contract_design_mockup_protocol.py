from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_vo import (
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
        self, request: DesignMockupFrameRequest
    ) -> Sequence[SceneLayer]:
        """Build ordered, scaled, anchored, independent design mockup planes for one frame."""

    @abstractmethod
    def load_psd_root_layers(
        self, psd_path: Path
    ) -> dict[str, tuple[tuple[int, int, int, int], object]]:
        """Extract root layers and bounding boxes from a PSD document."""

    @abstractmethod
    def archive_manifests(
        self,
        source_path: Path,
        scripting_manifest_path: Path,
        animator_manifest_path: Path,
        target_dir: Path | None = None,
    ) -> None:
        """Archive run manifests into XDG or workspace storage."""


__all__ = ["DesignMockupProtocol"]
