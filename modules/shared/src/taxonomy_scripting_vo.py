"""Combined Scripting Taxonomy VOs."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from enum import Enum, StrEnum

from modules.shared.src.common.taxonomy_common_vo import (
    BlendMode,
    Bounds,
    Opacity,
    Rect2D,
)
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_scripting_constant import (
    DEFAULT_FPS,
    HOLD_AFTER_REVEAL_SECONDS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)


class ZLayer(Enum):
    """Z-order layer position."""

    BOTTOM = -1
    MIDDLE = 0
    TOP = 1
    TOPMOST = 2


@dataclass(frozen=True)
class LayerId:
    """Unique identifier for a PSD layer."""

    value: str = ""


@dataclass
class ClassificationResult:
    """Describe one layer's supported static, brush, or drag behavior."""

    category: str
    reveal_style: RevealStyleVO
    reason: str = ""
    motion: str = ""
    source_direction: str = ""


@dataclass
class PsdLayerDataVO:
    """Data container for a single PSD layer."""

    name: str
    layer_id: str
    is_visible: bool
    left: int
    top: int
    width: int
    height: int
    opacity: int
    blend_mode_key: str
    parent_id: str | None = None
    is_group: bool = False
    child_layers: list[str] = field(default_factory=list)
    metadata: dict[str, object] = field(default_factory=dict)
    effects: list[str] = field(default_factory=list)
    raw_reference: object | None = None
    content_left: int = 0
    content_top: int = 0
    content_width: int = 0
    content_height: int = 0
    oriented_major: float = 0.0
    oriented_minor: float = 0.0
    oriented_angle: float = 0.0
    mask_texture_path: str | None = None

    def __repr__(self) -> str:
        """Return human-readable representation of PSD layer metadata."""
        return (
            f"PsdLayerDataVO({self.name}, id={self.layer_id}, "
            f"visible={self.is_visible}, {self.width}x{self.height}, "
            f"blend={self.blend_mode_key!r}, mask={self.mask_texture_path!r})"
        )


@dataclass(frozen=True)
class TimelineIdVO:
    """Stable identifier for one generated timeline."""

    value: str = ""


class RevealStyleVO(StrEnum):
    """Reveal animation style (FRD §2.3 constants)."""

    NONE = "none"
    BRUSH = "brush"
    DRAG = "drag"


@dataclass(frozen=True)
class AspectRatioVO:
    """Width-to-height aspect ratio."""

    value: float

    def __post_init__(self) -> None:
        """Validate positive aspect ratio."""
        if self.value <= 0:
            raise ValueError("AspectRatioVO must be positive")


@dataclass(frozen=True)
class LayerNameVO:
    """PSD layer name."""

    value: str

    @property
    def display_name(self) -> str:
        """Return the trimmed layer display name."""
        return self.value


@dataclass(frozen=True)
class TimelineConfigVO:
    """Configuration for timeline generation."""

    fps: float = DEFAULT_FPS
    sequencing: str = "STAGGERED"  # SEQUENTIAL, PARALLEL, STAGGERED
    max_duration_seconds: float = 60.0
    canvas_width: int = VIDEO_WIDTH
    canvas_height: int = VIDEO_HEIGHT
    # Shot-transition hold inserted after an animated layer's reveal + clip
    # when another animated layer follows (FR-003); 0.0 restores the
    # contiguous pre-hold sequencing.
    hold_after_reveal: float = HOLD_AFTER_REVEAL_SECONDS


@dataclass(frozen=True)
class PsdInfoVO:
    """Structured metadata about a PSD file."""

    has_layers: bool = False
    width: int = 0
    height: int = 0
    layer_count: int = 0
    top_level_count: int = 0


@dataclass(frozen=True)
class LayerClassificationVO:
    """Classification result for a single layer."""

    category: str = ""
    reveal_style: RevealStyleVO = field(default_factory=lambda: RevealStyleVO("none"))
    reason: str = ""
    motion: str = ""  # "horizontal" | "vertical" — FR 1.4, BRUSH & DRAG
    source_direction: str = "top"  # "top"|"left"|"right"|"bottom" — BRUSH & DRAG


@dataclass(frozen=True)
class LayerVO:
    """Generic layer representation used within the scripting domain."""

    layer_id: LayerId
    name: str
    bounds: Bounds = field(default_factory=Bounds)
    opacity: Opacity = field(default_factory=Opacity)
    z_layer: ZLayer = ZLayer.MIDDLE
    blend_mode: BlendMode = BlendMode.NORMAL
    is_visible: bool = True
    mask_texture_path: str | None = None

    @property
    def display_name(self) -> str:
        """Return the canonical layer name, whitespace-trimmed only.

        The character cap is display policy owned by the compositor layers row;
        manifest and downstream consumers carry the full PSD name (UIUX A-5).
        """
        return self.name.strip() if self.name else ""


@dataclass
class TimelineAction:
    """Action representing a single layer animation in the timeline."""

    layer_id: str
    start_time: float
    duration: float
    reveal_style: RevealStyleVO
    target_position: tuple | None = None
    motion: str = ""  # "horizontal" | "vertical" — FR 1.4, BRUSH & DRAG
    source_direction: str = (
        ""  # "top"|"bottom"|"left"|"right" | diagonal corners — BRUSH & DRAG
    )
    clip_duration: float = 0.0  # post-reveal silhouette clip phase in seconds


@dataclass(frozen=True)
class ManifestContextVO:
    """Resolved timing and naming context for building one scripting manifest."""

    fps: float = DEFAULT_FPS
    total_frames: int = 0
    total_duration: float = 0.0
    names: Mapping[str, str] | None = None
    visibility: Mapping[str, bool] | None = None
    layer_bounds: Mapping[str, Rect2D] = field(default_factory=dict)
    blend_modes: Mapping[str, str] | None = None
    mask_paths: Mapping[str, str] | None = None


@dataclass(frozen=True)
class LayerNameMapVO:
    """Mapping of layer IDs to layer names."""

    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class TimelineActionsVO:
    """Immutable ordered collection of timeline actions."""

    values: tuple[TimelineAction, ...] = ()

    @classmethod
    def from_iterable(
        cls, actions: Iterable[TimelineAction] | TimelineActionsVO
    ) -> TimelineActionsVO:
        """Normalize a compatible action iterable into the domain collection."""
        if isinstance(actions, TimelineActionsVO):
            return actions
        return cls(values=tuple(actions))

    def __bool__(self) -> bool:
        """Return True if collection has actions."""
        return bool(self.values)

    def __iter__(self) -> Iterator[TimelineAction]:
        """Iterate over the collection."""
        return iter(self.values)

    def __len__(self) -> int:
        """Return number of actions."""
        return len(self.values)


# ── AES402 single-entry-point envelopes ──────────────────────────────────────


class ScriptingOperationVO(str, Enum):
    """Request verbs the Scripting aggregate dispatches on."""

    PARSE_PSD = "parse_psd"
    VALIDATE_PSD = "validate_psd"
    CLASSIFY_LAYERS = "classify_layers"
    GENERATE_TIMELINE = "generate_timeline"
    GENERATE_MANIFEST = "generate_manifest"
    ORCHESTRATE = "orchestrate"


@dataclass(frozen=True)
class ScriptingRequestVO:
    """One requested Scripting verb and its operands."""

    operation: ScriptingOperationVO = ScriptingOperationVO.ORCHESTRATE
    psd_path: PsdFilePathVO | None = None
    layers: object | None = None
    config: TimelineConfigVO | None = None
    timeline: object | None = None
    layer_bounds: object | None = None
    output_path: ManifestPathVO | None = None
    stage_progress: object | None = None


@dataclass(frozen=True)
class ScriptingResponseVO:
    """Envelope wrapping the concrete value each Scripting verb returns."""

    operation: ScriptingOperationVO
    layers: object | None = None
    psd_info: object | None = None
    classifications: object | None = None
    timeline: object | None = None
    manifest_path: ManifestPathVO | None = None


__all__ = [
    "AspectRatioVO",
    "ClassificationResult",
    "LayerClassificationVO",
    "LayerId",
    "LayerNameMapVO",
    "LayerNameVO",
    "LayerVO",
    "ManifestContextVO",
    "PsdInfoVO",
    "PsdLayerDataVO",
    "RevealStyleVO",
    "ScriptingOperationVO",
    "ScriptingRequestVO",
    "ScriptingResponseVO",
    "TimelineAction",
    "TimelineActionsVO",
    "TimelineConfigVO",
    "TimelineIdVO",
    "ZLayer",
]
