from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)

"""Combined Scripting Taxonomy VOs."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum

from modules.shared.src.common.taxonomy_common_vo import LayerId, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    CompositorManifest as _CommonCompositorManifest,
)
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO as _CommonManifestPathVO,
)
from modules.shared.src.common.taxonomy_path_vo import (
    PsdFilePathVO as _CommonPsdFilePathVO,
)

CompositorManifest = _CommonCompositorManifest
ManifestPathVO = _CommonManifestPathVO
PsdFilePathVO = _CommonPsdFilePathVO


@dataclass
class ClassificationResult:
    """Describe one layer's supported static, brush, or drag behavior."""

    category: str
    reveal_style: RevealStyleVO
    reason: str = ""
    motion: str = ""
    source_direction: str = ""


class PsdLayerDataVO:
    """Immutable data container for a single PSD layer."""

    __slots__ = (
        "blend_mode_key",
        "child_layers",
        "content_height",
        "content_left",
        "content_top",
        "content_width",
        "effects",
        "height",
        "is_group",
        "is_visible",
        "layer_id",
        "left",
        "metadata",
        "name",
        "opacity",
        "oriented_angle",
        "oriented_major",
        "oriented_minor",
        "parent_id",
        "raw_reference",
        "top",
        "width",
    )

    def __init__(
        self,
        name: str,
        layer_id: str,
        is_visible: bool,
        left: int,
        top: int,
        width: int,
        height: int,
        opacity: int,
        blend_mode_key: str,
        parent_id: str | None = None,
        is_group: bool = False,
        child_layers: list[str] | None = None,
        metadata: dict[str, object] | None = None,
        effects: list[str] | None = None,
        raw_reference: object | None = None,
        content_left: int = 0,
        content_top: int = 0,
        content_width: int = 0,
        content_height: int = 0,
        oriented_major: float = 0.0,
        oriented_minor: float = 0.0,
        oriented_angle: float = 0.0,
    ):
        self.name = name
        self.layer_id = layer_id
        self.is_visible = is_visible
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.content_left = content_left
        self.content_top = content_top
        self.content_width = content_width
        self.content_height = content_height
        self.oriented_major = oriented_major
        self.oriented_minor = oriented_minor
        self.oriented_angle = oriented_angle
        self.opacity = opacity
        self.blend_mode_key = blend_mode_key
        self.parent_id = parent_id
        self.is_group = is_group
        self.child_layers = list(child_layers) if child_layers else []
        self.metadata = dict(metadata) if metadata else {}
        self.effects = list(effects) if effects else []
        self.raw_reference = raw_reference

    def __repr__(self) -> str:
        return (
            f"PsdLayerDataVO({self.name}, id={self.layer_id}, "
            f"visible={self.is_visible}, {self.width}x{self.height})"
        )


@dataclass
class LayerManifest:
    id: str
    name: str
    bounds: Rect2D
    visible: bool = True  # source-layer visibility from PSD (FRD criterion 6/7)
    sequence_folder: str = ""
    animation_type: str = ""
    motion: str = ""  # "horizontal" | "vertical" | "diagonal" — FR 1.4, BRUSH & DRAG
    source_direction: str = (
        ""  # "top"|"bottom"|"left"|"right" | diagonal corners — BRUSH & DRAG
    )
    visible_range: tuple = (0, 0)
    duration: float = 0.0  # reveal duration in seconds
    clip_duration: float = 0.0  # post-reveal silhouette clip duration in seconds


@dataclass
class ProjectManifest:
    project_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    layers: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ScriptingModuleNameVO:
    """Scripting module identifier."""

    value: str = "scripting"


@dataclass(frozen=True)
class TimelineIdVO:
    """Stable identifier for one generated timeline."""

    value: str = ""


@dataclass(frozen=True)
class LayerCountVO:
    """Number of PSD layers."""

    value: int

    def __post_init__(self):
        if self.value < 0:
            raise ValueError("LayerCountVO must be non-negative")


@dataclass(frozen=True)
class CanvasWidthVO:
    """Canvas width in pixels."""

    value: int = VIDEO_WIDTH


@dataclass(frozen=True)
class CanvasHeightVO:
    """Canvas height in pixels."""

    value: int = VIDEO_HEIGHT


@dataclass(frozen=True)
class SequenceIndexVO:
    """Position index within a sequence plan."""

    value: int


@dataclass(frozen=True)
class SegmentIdVO:
    """Unique identifier for a render segment."""

    value: str


class RevealStyleVO(StrEnum):
    """Reveal animation style (FRD §2.3 constants)."""

    NONE = "none"
    BRUSH = "brush"
    DRAG = "drag"


@dataclass(frozen=True)
class DirectionVO:
    """Spatial direction for drag/reveal animation."""

    value: str  # "top", "bottom", "left", "right"


@dataclass(frozen=True)
class CoverageRatioVO:
    """Layer coverage ratio of canvas (0.0-1.0)."""

    value: float

    def __post_init__(self):
        if not (0.0 <= self.value <= 1.0):
            raise ValueError("CoverageRatioVO must be between 0.0 and 1.0")


@dataclass(frozen=True)
class AspectRatioVO:
    """Width-to-height aspect ratio."""

    value: float

    def __post_init__(self):
        if self.value <= 0:
            raise ValueError("AspectRatioVO must be positive")


@dataclass(frozen=True)
class LayerNameVO:
    """PSD layer name."""

    value: str

    @property
    def display_name(self) -> str:
        return self.value


@dataclass(frozen=True)
class ClassificationReasonVO:
    """Explanation for a layer classification decision."""

    value: str


@dataclass(frozen=True)
class ProjectKeyVO:
    """Project identifier matching pattern [A-Z]{4,8}."""

    value: str

    def __post_init__(self):
        import re

        if not re.match(r"^[A-Z]{4,8}$", self.value):
            raise ValueError(f"ProjectKeyVO must match [A-Z]{{4,8}}, got: {self.value}")


@dataclass(frozen=True)
class TimelineConfigVO:
    """Configuration for timeline generation."""

    fps: float = DEFAULT_FPS
    sequencing: str = "STAGGERED"  # SEQUENTIAL, PARALLEL, STAGGERED
    max_duration_seconds: float = 60.0
    canvas_width: int = VIDEO_WIDTH
    canvas_height: int = VIDEO_HEIGHT


@dataclass(frozen=True)
class ReasonVO:
    """Reason for a scripting decision or error."""

    value: str


@dataclass(frozen=True)
class ErrorMessageVO:
    """Error message string value object."""

    value: str


@dataclass(frozen=True)
class PsdInfoVO:
    """Structured metadata about a PSD file."""

    has_layers: bool = False
    width: int = 0
    height: int = 0
    layer_count: int = 0


@dataclass(frozen=True)
class LayerClassificationVO:
    """Classification result for a single layer."""

    category: str = ""
    reveal_style: RevealStyleVO = field(default_factory=lambda: RevealStyleVO("none"))
    reason: str = ""
    motion: str = ""  # "horizontal" | "vertical" — FR 1.4, BRUSH & DRAG
    source_direction: str = "top"  # "top"|"left"|"right"|"bottom" — BRUSH & DRAG


@dataclass(frozen=True)
class ScriptingTimelineVO:
    """Opaque timeline produced by the scripting pipeline."""

    value: object


@dataclass(frozen=True)
class BlendModeKeyVO:
    """PSD blend mode key (e.g. 'normal', 'multiply')."""

    value: str


@dataclass(frozen=True)
class Bounds:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    @property
    def area(self) -> float:
        return float(self.width * self.height)


@dataclass(frozen=True)
class Layer:
    id: LayerId | None = field(default=None)
    name: str = "Layer"
    bounds: Bounds = field(default_factory=Bounds)
    opacity: float = 1.0
    visibility: bool = True
    z_index: int = 0


@dataclass(frozen=True)
class Document:
    canvas_width: int = VIDEO_WIDTH
    canvas_height: int = VIDEO_HEIGHT
    layers: list[Layer] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.canvas_width > 0 and self.canvas_height > 0 and len(self.layers) > 0


@dataclass(frozen=True)
class Timeline:
    fps: float = DEFAULT_FPS
    actions: list[TimelineAction] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max((a.start_time + a.duration for a in self.actions), default=0.0)


@dataclass
class TimelineAction:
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


@dataclass
class MotionPath:
    keyframes: list = field(default_factory=list)


@dataclass(frozen=True)
class Point2D:
    """2D point value object."""

    x: float = 0.0
    y: float = 0.0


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
        return bool(self.values)

    def __iter__(self) -> Iterator[TimelineAction]:
        return iter(self.values)

    def __len__(self) -> int:
        return len(self.values)


class SequencingStrategy(StrEnum):
    """Select how a legacy compositor utility schedules its actions."""

    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


__all__ = [
    "AspectRatioVO",
    "BlendModeKeyVO",
    "Bounds",
    "CanvasHeightVO",
    "CanvasWidthVO",
    "ClassificationReasonVO",
    "ClassificationResult",
    "CompositorManifest",
    "CoverageRatioVO",
    "DirectionVO",
    "Document",
    "ErrorMessageVO",
    "Layer",
    "LayerClassificationVO",
    "LayerCountVO",
    "LayerManifest",
    "LayerNameMapVO",
    "LayerNameVO",
    "ManifestPathVO",
    "MotionPath",
    "Point2D",
    "ProjectKeyVO",
    "ProjectManifest",
    "PsdFilePathVO",
    "PsdInfoVO",
    "PsdLayerDataVO",
    "ReasonVO",
    "RevealStyleVO",
    "ScriptingModuleNameVO",
    "ScriptingTimelineVO",
    "SegmentIdVO",
    "SequenceIndexVO",
    "SequencingStrategy",
    "Timeline",
    "TimelineAction",
    "TimelineActionsVO",
    "TimelineConfigVO",
    "TimelineIdVO",
]
