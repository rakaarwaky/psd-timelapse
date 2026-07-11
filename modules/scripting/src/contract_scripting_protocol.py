"""Scripting protocol facade (contract layer).

Re-exports shared scripting/domain symbols required by the scripting
capability layer and defines the protocol value objects that were
intentionally removed from ``modules.shared`` during the AES v2
simplification (commit 4a440b1) but are still referenced by this module's
capabilities.

Constructor signatures match the call sites so the module imports and lints
cleanly without resurrecting the deleted shared-domain model.
"""

from dataclasses import dataclass, field
from enum import StrEnum

from modules.shared.src.common.taxonomy_common_vo import (
    AssetType,
    Keyframe,
    PsdValidationResult,
    QualityPreset,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    DesignNarrative,
    NarrativePerspective,
    SequencePlan,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity

# --- Status constants -------------------------------------------------------

STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_MISSING = "missing"

# --- Frame-rate constant (accessed as FPS.value at call sites) --------------


@dataclass(frozen=True)
class _Fps:
    value: float = 24.0


FPS = _Fps()

# --- Enum-style protocol symbols --------------------------------------------


class RevealStyle(StrEnum):
    BRUSH = "brush"
    DRAG = "drag"
    FADE = "fade"
    NONE = "none"


class Orientation(StrEnum):
    HORIZONTAL = "landscape"
    VERTICAL = "portrait"
    SQUARE = "square"


class PathDirection(StrEnum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class SequencingStrategy(StrEnum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


class SimulationMode(StrEnum):
    LINEAR_TIMELAPSE = "linear_timelapse"
    METHODICAL_CONSTRUCTION = "methodical_construction"
    CHAOTIC_EXPLORATION = "chaotic_exploration"
    DRAMATIC_REVEAL = "dramatic_reveal"
    ORGANIC_SESSION = "organic_session"


class PsdComplianceLevel(StrEnum):
    STRICT = "strict"
    NON_COMPLIANT = "non_compliant"


class EasingFunction(StrEnum):
    EASE_IN_OUT = "ease_in_out"
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"


class BrushPathType(StrEnum):
    STRAIGHT = "straight"
    CURVED = "curved"
    ARC = "arc"


class CameraType(StrEnum):
    FREE = "free"
    ORBIT = "orbit"
    DOLLY = "dolly"


# --- Result / error wrappers ------------------------------------------------


@dataclass
class Ok:
    value: object


@dataclass
class Err:
    error: object


@dataclass
class ResultBox:
    inner: object


@dataclass
class HierarchyResult:
    total_layers: int = 0
    root_layers: int = 0
    child_layers: int = 0
    max_depth: int = 0


# --- Value objects used by capability call sites ----------------------------


@dataclass
class ClassificationResult:
    category: object
    reveal_style: object
    reason: str = ""
    direction: str = "top"


@dataclass
class LayerAnalysis:
    layer_id: object
    orientation: object
    duration: float
    area_ratio: float = 0.0


@dataclass
class LayerEntity:
    layer_id: object
    name: object
    layer_type: object
    transform: object
    visible: bool = True
    blend_mode: object = None
    is_group: bool = False
    metadata: dict = field(default_factory=dict)


@dataclass
class TimelineEntity:
    timeline_id: object = None
    duration: object = None
    frame_rate: object = None
    world_id: object = None
    actions: list = field(default_factory=list)


@dataclass
class TimelineAction:
    layer_id: object
    start_time: float
    duration: float
    reveal_style: object
    target_position: object = None


@dataclass
class Duration:
    seconds: float = 0.0


@dataclass
class FrameRate:
    fps: float = 24.0


@dataclass
class WorldId:
    value: object = None


@dataclass
class ViewportEntity:
    id: object = None
    width: int = 1920
    height: int = 1080


@dataclass
class CameraAction:
    target_id: object
    action_type: str = "move"
    duration: float = 0.0
    easing: object = None
    metadata: dict = field(default_factory=dict)


@dataclass
class MotionPath:
    keyframes: list = field(default_factory=list)


@dataclass
class AnimationPlan:
    motion_paths: dict = field(default_factory=dict)
    duration: object = None


@dataclass
class RenderSegment:
    segment_id: object
    start_frame: int
    end_frame: int
    active_layers: list = field(default_factory=list)
    complexity_score: float = 1.0
    estimated_render_time: float = 0.0
    memory_estimate_mb: float = 0.0
    tags: list = field(default_factory=list)


@dataclass
class LayerManifest:
    id: object
    name: object
    sequence_folder: str = ""
    animation_type: object = None
    visible_range: tuple = (0, 0)


@dataclass
class CompositorManifest:
    total_frames: int = 0
    fps: float = 24.0
    duration_seconds: float = 0.0
    layers: list = field(default_factory=list)


@dataclass
class ProjectManifest:
    project_id: object = None
    created_at: object = None
    updated_at: object = None
    layers: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass
class ChangeEntry:
    entity_id: object
    change_type: str = ""
    details: dict = field(default_factory=dict)


@dataclass
class ValidationRule:
    rule_id: str = ""
    condition: str = ""
    error_message: str = ""
    severity: str = "ERROR"
    context: dict = field(default_factory=dict)
    remediation_steps: list = field(default_factory=list)


@dataclass
class SmartAction:
    layer_id: object
    reveal_style: object
    start_time: float
    duration: float
    target_position: object = None
    path_direction: object = None
    analysis: dict = field(default_factory=dict)
    brush_path_type: object = None


@dataclass
class ModuleValidationReport:
    status: str = "ok"
    issues: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.status == STATUS_OK

    @property
    def failed(self) -> bool:
        return self.status != STATUS_OK


# --- Type aliases (annotations only) ----------------------------------------

SpecPsdIntegrity = object
SpecRenderable = object
PsdIntegrityConstraints = object
ValidationRuleValue = ValidationRule
ScriptDirectorConfig = object


# --- Module-level helpers ---------------------------------------------------


def sort_layers_by_z_index(layers: list) -> list:
    """Return layers ordered by their z-index (descending: top layer first)."""

    def _z(layer: object) -> int:
        z = getattr(layer, "z_layer", None)
        if z is None:
            return 0
        return getattr(z, "value", z) or 0

    return sorted(layers, key=_z, reverse=True)


def write_text(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


__all__ = [
    "STATUS_OK",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "FPS",
    "RevealStyle",
    "Orientation",
    "PathDirection",
    "SequencingStrategy",
    "SimulationMode",
    "PsdComplianceLevel",
    "EasingFunction",
    "BrushPathType",
    "CameraType",
    "Ok",
    "Err",
    "ResultBox",
    "HierarchyResult",
    "ClassificationResult",
    "LayerAnalysis",
    "LayerEntity",
    "TimelineEntity",
    "TimelineAction",
    "Duration",
    "FrameRate",
    "WorldId",
    "ViewportEntity",
    "CameraAction",
    "MotionPath",
    "AnimationPlan",
    "RenderSegment",
    "LayerManifest",
    "CompositorManifest",
    "ProjectManifest",
    "ChangeEntry",
    "ValidationRule",
    "SmartAction",
    "ModuleValidationReport",
    "SpecPsdIntegrity",
    "SpecRenderable",
    "PsdIntegrityConstraints",
    "ValidationRuleValue",
    "ScriptDirectorConfig",
    "AssetType",
    "Keyframe",
    "PsdValidationResult",
    "QualityPreset",
    "DesignNarrative",
    "NarrativePerspective",
    "SequencePlan",
    "WorldEntity",
    "sort_layers_by_z_index",
    "write_text",
]
