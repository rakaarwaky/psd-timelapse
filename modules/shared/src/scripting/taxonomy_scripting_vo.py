"""Combined Scripting Taxonomy VOs."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum, StrEnum
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import (
    BlendMode,
    Bounds,
    Opacity,
    Rect2D,
)
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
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


@dataclass(frozen=True)
class OutputPaths:
    """Standardized output paths for a PSD project."""

    manifest: Path = field(default_factory=Path)
    timeline: Path = field(default_factory=Path)
    motion: Path = field(default_factory=Path)

    @staticmethod
    def manifest_path(timestamp: str | None = None) -> Path:
        """Generate manifest path using XDG standard data directory."""
        ts = timestamp or datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        return XDGPaths.data_dir() / "manifest" / f"scripting-manifest-{ts}.json"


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

    def __repr__(self) -> str:
        """Return human-readable representation of PSD layer metadata."""
        return (
            f"PsdLayerDataVO({self.name}, id={self.layer_id}, "
            f"visible={self.is_visible}, {self.width}x{self.height})"
        )


@dataclass
class ProjectManifest:
    """Serializable project manifest containing layered timeline metadata."""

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

    def __post_init__(self) -> None:
        """Validate that layer count is non-negative."""
        if self.value < 0:
            raise ValueError("LayerCountVO must be non-negative")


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

    def __post_init__(self) -> None:
        """Validate coverage ratio bounds."""
        if not 0.0 <= self.value <= 1.0:
            raise ValueError("CoverageRatioVO must be between 0.0 and 1.0")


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

    @property
    def is_visible(self) -> bool:
        """Check if layer is visible (opacity > 0)."""
        return self.opacity.value > 0

    @property
    def display_name(self) -> str:
        """Return the layer name, trimmed to 50 chars."""
        return self.name.strip()[:50] if self.name else ""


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
        """Return True if collection contains actions."""
        return bool(self.values)

    def __iter__(self) -> Iterator[TimelineAction]:
        """Iterate over timeline actions."""
        return iter(self.values)

    def __len__(self) -> int:
        """Return number of timeline actions."""
        return len(self.values)


__all__ = [
    "AspectRatioVO",
    "ClassificationResult",
    "CoverageRatioVO",
    "DirectionVO",
    "LayerClassificationVO",
    "LayerCountVO",
    "LayerId",
    "LayerNameMapVO",
    "LayerNameVO",
    "LayerVO",
    "ManifestContextVO",
    "OutputPaths",
    "ProjectManifest",
    "PsdInfoVO",
    "PsdLayerDataVO",
    "RevealStyleVO",
    "TimelineAction",
    "TimelineActionsVO",
    "TimelineConfigVO",
    "TimelineIdVO",
    "ZLayer",
]
