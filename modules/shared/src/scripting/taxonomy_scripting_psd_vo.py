"""
Purpose: PSD-specific value objects — paths, canvas settings, layer metadata, and timeline config.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import List

from .taxonomy_scripting_constant import (
    DEFAULT_FPS,
    DEFAULT_PROJECT_KEY,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
)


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
    FADE = "fade"
    INSTANT = "instant"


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
    def from_list(cls, ids: List[str]) -> "BackgroundLayerIdsVO":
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
    project_key: ProjectKeyVO = field(default_factory=lambda: ProjectKeyVO(DEFAULT_PROJECT_KEY))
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


__all__ = [
    "PsdFilePathVO",
    "ScriptingModuleNameVO",
    "LayerCountVO",
    "CanvasWidthVO",
    "CanvasHeightVO",
    "SequenceIndexVO",
    "SegmentIdVO",
    "RevealStyleVO",
    "DirectionVO",
    "CoverageRatioVO",
    "AspectRatioVO",
    "LayerNameVO",
    "ClassificationReasonVO",
    "ProjectKeyVO",
    "TimelineConfigVO",
    "NarratorVO",
    "ManifestPathVO",
    "BackgroundLayerIdsVO",
    "ReasonVO",
    "ErrorMessageVO",
    "ParseOptionsVO",
    "PsdInfoVO",
    "LayerClassificationVO",
    "ScriptingTimelineVO",
    "BlendModeKeyVO",
    "FrameRatePresetVO",
]
