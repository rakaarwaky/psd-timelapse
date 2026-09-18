"""Value objects for the visual-debug composition contract (ARCH S1).

The debug frame requests carry everything the Compositor needs to rasterize one
diagnostic frame; the CLI surface only states which frame it wants and where it
should land, so scene-graph assembly stays inside the Compositor module.
"""

from dataclasses import dataclass, field
from typing import Final

from modules.shared.src.common.taxonomy_common_constant import DEFAULT_OUTPUT_SIZE
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneLayer,
)

# Diagnostic renders are certified against the locked portrait output spec.
DEBUG_OUTPUT_SIZE: Final[tuple[int, int]] = DEFAULT_OUTPUT_SIZE


@dataclass(frozen=True)
class DebugFrameRequestVO:
    """Compose one mockup debug frame: mapped layers shot with one camera."""

    camera: CameraState
    output_path: FilePath
    layers: tuple[SceneLayer, ...] = ()
    frame_index: int = 0
    fps: float = 30.0
    output_size: tuple[int, int] = field(default=DEBUG_OUTPUT_SIZE)


@dataclass(frozen=True)
class DebugCursorFrameRequestVO:
    """Composite one cursor overlay onto the debug checkerboard backdrop."""

    output_path: FilePath
    cursor_path: FilePath | None = None
    frame_index: int = 0
    output_size: tuple[int, int] = field(default=DEBUG_OUTPUT_SIZE)


__all__ = [
    "DEBUG_OUTPUT_SIZE",
    "DebugCursorFrameRequestVO",
    "DebugFrameRequestVO",
]
