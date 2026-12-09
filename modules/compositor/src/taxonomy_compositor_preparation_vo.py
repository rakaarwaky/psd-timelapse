"""Value objects carried across the compositor run-preparation boundary.

``prepare_scene`` plans two manifests, resolves the static scene geometry and
assembles the run-static scene. These carriers move those products between the
agent, which owns the sequence, and the planning and layout capabilities, which
own the work, so no primitive tuple crosses a contract signature.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    ScreenSpaceTransform,
)

# One run keeps every generated scene texture under this work-directory folder.
SCENE_TEXTURE_DIR: Final[str] = "scene-textures"


@dataclass(frozen=True)
class CompositorRunPathsVO:
    """Paths one preparation run reserves for itself under its work directory."""

    source_path: Path
    work_dir: Path
    scene_tex_dir: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path


@dataclass(frozen=True)
class CompositorManifestsVO:
    """Layer payloads of both generated manifests and the declared timeline.

    ``declared_total_frames`` and ``declared_fps`` are the animator manifest's
    own numbers, coerced while reading so the timing check has primitives to
    judge rather than an unvalidated JSON member.
    """

    scripting_layers: list[dict[str, object]]
    animator_layers: dict[str, object]
    declared_total_frames: int
    declared_fps: float


@dataclass(frozen=True)
class CompositorTimingVO:
    """Validated timeline of one run, read from the animator manifest."""

    total_frames: int
    fps: float


@dataclass(frozen=True)
class SceneLayoutVO:
    """Resolved scene geometry, mappings, and plane set for one run."""

    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    canvas_size: tuple[int, int]
    scene_origin: tuple[int, int]
    design_mockup_layers: tuple[SceneLayer, ...]
    runtime_document_rect: tuple[int, int, int, int]
    frame_mapping: CanvasMapping
    screen_transform: ScreenSpaceTransform


__all__ = [
    "SCENE_TEXTURE_DIR",
    "CompositorManifestsVO",
    "CompositorRunPathsVO",
    "CompositorTimingVO",
    "SceneLayoutVO",
]
