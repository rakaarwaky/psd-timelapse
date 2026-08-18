from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
    DEFAULT_PROJECT_KEY,
    RENDER_BACKEND_PILLOW,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)

"""Combined Scripting Taxonomy VOs."""

from dataclasses import dataclass, field
from enum import Enum, StrEnum

from modules.shared.src.common.taxonomy_common_vo import LayerId


@dataclass
class ClassificationResult:
    """Describe one layer's supported static, brush, or drag behavior."""

    category: str
    reveal_style: RevealStyleVO
    reason: str = ""
    motion: str = ""
    source_direction: str = ""


class LayerFilterMode(Enum):
    """How to filter PSD layers during parsing."""

    ALL = "all"
    VISIBLE_ONLY = "visible_only"
    TOP_LEVEL_ONLY = "top_level"
    EXCLUDE_GROUPS = "exclude_groups"


@dataclass(frozen=True)
class PSDParseConfig:
    """Configuration for PSD file parsing."""

    max_layer_depth: int | None = None
    filter_mode: LayerFilterMode = LayerFilterMode.ALL
    include_hidden_layers: bool = False
    include_groups: bool = True
    include_adjustment_layers: bool = False
    include_mask_layers: bool = True
    max_file_size_mb: int = 500
    timeout_seconds: int = 300

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


@dataclass(frozen=True)
class RenderConfig:
    """Configuration for the rendering pipeline and final video output."""

    backend: str = RENDER_BACKEND_PILLOW
    output_path: str = "./output.mp4"
    width: int = VIDEO_WIDTH
    height: int = VIDEO_HEIGHT
    fps: int = int(DEFAULT_FPS)
    codec: str = "libx264"
    quality: str = "high"
    crf: int = 18
    pixel_format: str = "yuv420p"
    antialiasing: bool = True
    motion_blur: bool = False
    motion_blur_samples: int = 8
    batch_size: int = 16
    max_workers: int = 4
    use_gpu: bool = False

    @property
    def is_parallel(self) -> bool:
        return self.max_workers > 1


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
class CompositorManifest:
    psd_path: str | None = None
    total_frames: int = 0
    fps: float = DEFAULT_FPS
    duration_seconds: float = 0.0
    layers: list = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict

        return json.dumps(asdict(self), indent=2)


@dataclass
class ProjectManifest:
    project_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    layers: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass(frozen=True)
class PsdFilePathVO:
    """Absolute path to a PSD file."""

    value: str


@dataclass(frozen=True)
class ScriptingModuleNameVO:
    """Scripting module identifier."""

    value: str = "scripting"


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
class NarratorVO:
    """Narrative style descriptor."""

    value: str  # "technical", "creative"


@dataclass(frozen=True)
class ManifestPathVO:
    """Filesystem path where a render manifest is written."""

    value: str


@dataclass(frozen=True)
class BackgroundLayerIdsVO:
    """List of background layer identifiers."""

    ids: tuple = ()

    @classmethod
    def from_list(cls, ids: list[str]) -> BackgroundLayerIdsVO:
        return cls(ids=tuple(ids))


@dataclass(frozen=True)
class ReasonVO:
    """Reason for a scripting decision or error."""

    value: str


@dataclass(frozen=True)
class ErrorMessageVO:
    """Error message string value object."""

    value: str


@dataclass(frozen=True)
class ParseOptionsVO:
    """Options controlling PSD parsing behaviour."""

    fps: float = DEFAULT_FPS
    project_key: ProjectKeyVO = field(
        default_factory=lambda: ProjectKeyVO(DEFAULT_PROJECT_KEY)
    )
    include_images: bool = False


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
class FrameRatePresetVO:
    """Named frame-rate preset identifier (e.g. '24fps', 'cinematic')."""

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


class BrushPathType(StrEnum):
    STRAIGHT = "straight"
    CURVED = "curved"
    ARC = "arc"


class CameraType(StrEnum):
    FREE = "free"
    ORBIT = "orbit"
    DOLLY = "dolly"


@dataclass
class TimelineEntity:
    timeline_id: str = ""
    duration: float = 0.0
    frame_rate: float = 24.0
    world_id: str = ""
    actions: list = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max(
            (
                a.start_time + a.duration + getattr(a, "clip_duration", 0.0)
                for a in self.actions
            ),
            default=0.0,
        )

    def calculate_add_action(self, action: TimelineAction) -> None:
        self.actions.append(action)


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
class ViewportEntity:
    id: str = ""
    width: int = 1920
    height: int = 1080


@dataclass
class CameraAction:
    target_id: str
    action_type: str = "move"
    duration: float = 0.0
    easing: str = "ease_in_out"
    metadata: dict = field(default_factory=dict)


@dataclass
class MotionPath:
    keyframes: list = field(default_factory=list)


@dataclass
class RenderSegment:
    segment_id: SegmentIdVO
    start_frame: int
    end_frame: int
    active_layers: list = field(default_factory=list)
    complexity_score: float = 1.0
    estimated_render_time: float = 0.0
    memory_estimate_mb: float = 0.0
    tags: list = field(default_factory=list)

    def is_complex(self) -> bool:
        return self.complexity_score > 0.8


@dataclass
class SmartAction:
    layer_id: str
    reveal_style: RevealStyleVO
    start_time: float
    duration: float
    target_position: tuple | None = None
    path_direction: DirectionVO | None = None
    analysis: dict = field(default_factory=dict)
    brush_path_type: BrushPathType | None = None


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
class ScriptContentVO:
    """Generated script content string."""

    value: str = ""


"""Small shared sequencing value used by the legacy compositor surface."""


class SequencingStrategy(StrEnum):
    """Select how a legacy compositor utility schedules its actions."""

    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


__all__ = [
    "AspectRatioVO",
    "BackgroundLayerIdsVO",
    "BlendModeKeyVO",
    "Bounds",
    "BrushPathType",
    "CameraAction",
    "CameraType",
    "CanvasHeightVO",
    "CanvasWidthVO",
    "ClassificationReasonVO",
    "ClassificationResult",
    "CompositorManifest",
    "CoverageRatioVO",
    "DirectionVO",
    "Document",
    "ErrorMessageVO",
    "FrameRatePresetVO",
    "Layer",
    "LayerClassificationVO",
    "LayerCountVO",
    "LayerFilterMode",
    "LayerManifest",
    "LayerNameMapVO",
    "LayerNameVO",
    "ManifestPathVO",
    "MotionPath",
    "NarratorVO",
    "PSDParseConfig",
    "ParseOptionsVO",
    "Point2D",
    "ProjectKeyVO",
    "ProjectManifest",
    "PsdFilePathVO",
    "PsdInfoVO",
    "PsdLayerDataVO",
    "ReasonVO",
    "RenderConfig",
    "RenderSegment",
    "RevealStyleVO",
    "ScriptContentVO",
    "ScriptingModuleNameVO",
    "ScriptingTimelineVO",
    "SegmentIdVO",
    "SequenceIndexVO",
    "SequencingStrategy",
    "SmartAction",
    "Timeline",
    "TimelineAction",
    "TimelineConfigVO",
    "TimelineEntity",
    "ViewportEntity",
]
