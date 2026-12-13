# PURPOSE: Animator manifest value objects representing outputs.
# Also defines the single-entry-point request/response envelopes for the
# Animator aggregate's ``execute`` method (AES402).

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from enum import Enum

from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.taxonomy_common_vo import FilePath, Rect2D


@dataclass(frozen=True)
class FrameNumber:
    """Frame number index in timeline."""

    value: int = 0


@dataclass(frozen=True)
class MotionKeyframeVO:
    """Position and opacity keyframe for layer motion generation."""

    frame: int
    x: float
    y: float
    opacity: float


@dataclass(frozen=True)
class BrushKeyframeVO:
    """Brush parameters keyframe for pixel reveal animation."""

    frame: int
    pressure: float
    size: float
    opacity: float


@dataclass(frozen=True)
class DragKeyframeVO:
    """Offset/position keyframe for layer drag animation."""

    frame: int
    x: float
    y: float


@dataclass(frozen=True)
class SourceDirectionVO:
    """Validated source edge for deterministic layer entrance."""

    value: str = "top"

    def __post_init__(self) -> None:
        valid = {
            "top",
            "bottom",
            "left",
            "right",
            "center",
            "top-left",
            "top-right",
            "bottom-left",
            "bottom-right",
        }
        if self.value not in valid:
            raise ValueError(f"Invalid source direction: {self.value}")


@dataclass(frozen=True)
class FrameRangeVO:
    """Inclusive frame interval for one layer animation."""

    start: FrameNumber
    end: FrameNumber

    def __post_init__(self) -> None:
        if self.start.value < 0 or self.end.value < self.start.value:
            raise ValueError("FrameRangeVO requires 0 <= start <= end")


@dataclass(frozen=True)
class AnimatorLayerManifestVO:
    """Animation keyframes and mandatory metadata carried from Scripting."""

    layer_id: str
    name: str
    animation_type: str
    source_direction: SourceDirectionVO
    frame_range: FrameRangeVO
    bounds: Rect2D
    visible: bool = True
    motion_keyframes: list[MotionKeyframeVO] = field(default_factory=list)
    brush_keyframes: list[BrushKeyframeVO] = field(default_factory=list)
    drag_keyframes: list[DragKeyframeVO] = field(default_factory=list)


@dataclass(frozen=True)
class AnimatorManifestVO:
    """Root manifest combining overall animation configurations and layers."""

    total_frames: int
    fps: float
    duration_seconds: float
    layers: dict[str, AnimatorLayerManifestVO] = field(default_factory=dict)
    camera_keyframes: list[object] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


# ── AES402 single-entry-point envelopes ──────────────────────────────────────


class AnimatorOperationVO(str, Enum):
    """Request verbs the Animator aggregate dispatches on."""

    READ_MANIFEST = "read_manifest"
    CALCULATE_TIMELINE = "calculate_timeline"
    WRITE_MANIFEST = "write_manifest"
    ORCHESTRATE = "orchestrate"


@dataclass(frozen=True)
class AnimatorRequestVO:
    """One requested Animator verb and its operands."""

    operation: AnimatorOperationVO = AnimatorOperationVO.ORCHESTRATE
    manifest_path: FilePath | None = None
    animator_manifest: AnimatorManifestVO | None = None
    output_path: FilePath | None = None
    psd_path: FilePath | None = None
    progress_callback: Callable[[int, int, str], None] | None = None
    scripting_manifest: ScriptingManifest | None = None


@dataclass(frozen=True)
class AnimatorResponseVO:
    """Envelope wrapping the concrete value each Animator verb returns."""

    operation: AnimatorOperationVO
    manifest_value: object | None = None
    manifest_path: FilePath | None = None


__all__ = [
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "AnimatorOperationVO",
    "AnimatorRequestVO",
    "AnimatorResponseVO",
    "BrushKeyframeVO",
    "DragKeyframeVO",
    "FrameNumber",
    "FrameRangeVO",
    "MotionKeyframeVO",
    "SourceDirectionVO",
]
