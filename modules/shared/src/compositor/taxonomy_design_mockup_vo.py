"""Value objects describing Design Mockup frame rendering requests."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasMapping,
    SceneLayer,
    ScreenSpaceTransform,
)

LayerImageMap = Mapping[str, tuple[tuple[int, int, int, int], object]]


@dataclass(frozen=True)
class DesignMockupFrameRequest:
    """Immutable input bundle required to render one Design Mockup frame."""

    base_layers: Sequence[SceneLayer]
    layer_images: LayerImageMap
    manifest_layers: Sequence[Mapping[str, object]]
    animator_layers: Mapping[str, object]
    frame_index: int
    canvas_size: tuple[int, int]
    texture_dir: Path
    scene_origin: tuple[int, int]
    screen_transform: ScreenSpaceTransform
    camera_state: CameraState
    output_size: tuple[int, int]
    mapping: CanvasMapping | None = None


__all__ = ["DesignMockupFrameRequest", "LayerImageMap"]
