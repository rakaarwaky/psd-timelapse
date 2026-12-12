"""Value objects for the visual-debug composition contract (ARCH S1).

The debug frame requests carry everything the Compositor needs to rasterize one
diagnostic frame; the CLI surface only states which frame it wants and where it
should land, so scene-graph assembly stays inside the Compositor module.

The aggregate-level dispatch types (``DebugOperationVO``,
``DebugRequestVO``, ``DebugResponseVO``) speak the layer
boundary in taxonomy VOs only: the operation enum is the verb, the request VO
carries the operands, and the response envelope wraps the concrete result.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Final

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CompositedSceneVO,
)

if TYPE_CHECKING:
    from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO
from modules.shared.src.taxonomy_common_constant import DEFAULT_OUTPUT_SIZE
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO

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
class DebugSubdirVO:
    """One XDG debug subdirectory name (``ui-<stem>``, ``mockup-<stem>``, …).

    A bounded namespace token the compositor debug aggregate resolves to an
    on-disk directory; wrapped so the layer boundary speaks taxonomy VOs
    instead of a bare ``str`` (AES402).
    """

    value: str

    def __post_init__(self) -> None:
        """Reject empty or path-bearing subdir tokens."""
        if not self.value.strip():
            raise ValueError("debug subdir name is required")
        if "/" in self.value or "\\" in self.value:
            raise ValueError("debug subdir name must be a single path segment")


@dataclass(frozen=True)
class DebugCursorFrameRequestVO:
    """Composite one cursor overlay onto the debug checkerboard backdrop."""

    output_path: FilePath
    cursor_path: FilePath | None = None
    frame_index: int = 0
    output_size: tuple[int, int] = field(default=DEBUG_OUTPUT_SIZE)
    scene_frame: SceneFrame | None = None
    cursor_sprite: "InteractionSpriteVO | None" = None
    brush_sprite: "InteractionSpriteVO | None" = None


# ─── Aggregate dispatch VOs (AES402 single-entry-point envelopes) ────────────


class DebugOperationVO(Enum):
    """Request verbs the compositor debug aggregate dispatches on."""

    RESOLVE_DEBUG_DIR = "resolve_debug_dir"
    RUN_UI = "run_ui"
    RUN_MOCKUP = "run_mockup"
    RUN_MOCKUP_FROM_SCENE = "run_mockup_from_scene"
    RUN_CURSOR = "run_cursor"
    RUN_CURSOR_FROM_SCENE = "run_cursor_from_scene"
    RUN_INSPECT = "run_inspect"


@dataclass(frozen=True)
class DebugRequestVO:
    """One requested debug verb and its operands."""

    operation: DebugOperationVO = DebugOperationVO.RESOLVE_DEBUG_DIR
    subdir: DebugSubdirVO | None = None
    explicit_dir: FilePath | None = None
    file_path: PsdFilePathVO | None = None
    frame_index: int | None = 0
    output_path: FilePath | None = None
    output_dir: FilePath | None = None
    contact_sheet: bool = False
    scene: CompositedSceneVO | None = None
    as_json: bool = False


@dataclass(frozen=True)
class DebugResponseVO:
    """Envelope wrapping the concrete value each debug verb returns."""

    operation: DebugOperationVO
    debug_dir: FilePath | None = None
    exit_code: int = 0
    rendered_frames: object | None = None


__all__ = [
    "DEBUG_OUTPUT_SIZE",
    "DebugCursorFrameRequestVO",
    "DebugFrameRequestVO",
    "DebugOperationVO",
    "DebugRequestVO",
    "DebugResponseVO",
    "DebugSubdirVO",
]
