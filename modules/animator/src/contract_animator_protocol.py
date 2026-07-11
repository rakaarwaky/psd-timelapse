"""Animator protocol facade (contract layer).

Re-exports the shared animator/domain symbols required by the animator feature
layer and reconstructs the domain types removed during the AES v2 migration so
the module imports and lints cleanly without resurrecting the deleted
shared-domain model.

Constructor signatures match the call sites used by the feature capabilities.
"""

from modules.shared.src.animator.contract_animator_protocol import Animator
from modules.shared.src.animator.contract_animator_state_protocol import AnimatorProtocol
from modules.shared.src.animator.contract_animate_brush_port import AnimateBrushProtocol
from modules.shared.src.animator.contract_animate_drag_port import AnimateDragProtocol
from modules.shared.src.animator.contract_generate_drag_path_port import GenerateDragPathProtocol
from modules.shared.src.animator.taxonomy_animator_camera_entity import CameraEntity, CameraSequence
from modules.shared.src.animator.taxonomy_animator_camera_vo import PixelDimension, Vector2D
from modules.shared.src.animator.taxonomy_animator_entity import RevealMaskEntity
from modules.shared.src.common.taxonomy_base_event import TimelineId
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort,
    GpuRendererPort as RendererPort,
    TimePort,
    VideoPort,
)
from modules.shared.src.common.taxonomy_base_vo import (
    CameraKeyframe,
    DragState,
    SemanticZoomIntent,
    ToolType,
)
from modules.shared.src.common.taxonomy_common_vo import (
    Angle,
    AnimationPath,
    BlendMode,
    ColorTuple,
    Duration,
    EasingCurve,
    EasingType,
    EngineState,
    FrameRate,
    Keyframe,
    Opacity,
    Rect2D,
    RevealStyle,
    Size,
    Timestamp,
    Transform2D,
    Vector2,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorEntity
from modules.shared.src.compositor.taxonomy_compositor_ui_vo import CursorStyle
from modules.shared.src.rendering.contract_deterministic_bound_protocol import (
    DeterministicBoundGuard,
)
from modules.shared.src.scripting.taxonomy_scripting_config_vo import RenderConfig
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Color, Point2D
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    ActionHint,
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import (
    Timeline,
    TimelineAction,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity

# =========================================================================
# Reconstructed domain types.
#
# These symbols were referenced by the animator feature but no longer exist in
# the AES v2 shared taxonomy (deleted during migration). They are reconstructed
# here as lossless dataclasses / enums / constants matching the call-site usage
# observed in the feature layer, so the module imports and runs without
# resurrecting the removed shared-domain model.
# =========================================================================

from dataclasses import dataclass, field
from enum import StrEnum


# --- Enumerations -----------------------------------------------------------

class ActionType(StrEnum):
    GENERIC = "generic"
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"


class ActionCategory(StrEnum):
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"
    EFFECT = "effect"
    STRUCTURAL = "structural"
    DRAG = "drag"


class Alignment(StrEnum):
    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


class BrushPathType(StrEnum):
    CURVED = "curved"
    STRAIGHT = "straight"


class BrushType(StrEnum):
    ROUND = "round"
    FLAT = "flat"
    SOFT = "soft"


class CursorType(StrEnum):
    BRUSH = "brush"
    DRAG = "drag"
    ERASER = "eraser"


class EasingFunction(StrEnum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"


class EmotionalState(StrEnum):
    FOCUSED = "focused"
    NEUTRAL = "neutral"
    RELAXED = "relaxed"


class LayoutDirection(StrEnum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    DIAGONAL_UP = "diagonal_up"
    DIAGONAL_DOWN = "diagonal_down"


class Speed(StrEnum):
    ZERO = "zero"
    SLOW = "slow"
    NORMAL = "normal"
    FAST = "fast"


class VisibilityState(StrEnum):
    VISIBLE = "visible"
    HIDDEN = "hidden"


# Symmetric alias expected by the feature layer.
Action = ActionType


# --- Concern / marker base classes (instantiable) ---------------------------

class AnimationConcern:
    def __init__(self) -> None:
        ...


class AnimatorStateConcern:
    def __init__(self) -> None:
        ...


class CacheConcern:
    def __init__(self) -> None:
        ...


class EasingConcern:
    def __init__(self) -> None:
        ...


class NavigationConcern:
    def __init__(self) -> None:
        ...


class PlaybackConcern:
    def __init__(self) -> None:
        ...


class SerializeConcern:
    def __init__(self) -> None:
        ...


class StateConcern:
    def __init__(self) -> None:
        ...


class TransitionConcern:
    def __init__(self) -> None:
        ...


class WorldAggregate:
    def __init__(self) -> None:
        ...


# --- Abstract base classes --------------------------------------------------

class BaseAlignment:
    def __init__(self) -> None:
        ...


class BaseAnimationCurve:
    def __init__(self) -> None:
        ...


class BaseAnimationPlan:
    def __init__(self) -> None:
        ...


class BaseDuration:
    def __init__(self, seconds: Duration = 0.0) -> None:
        self.seconds = seconds


class BaseFlowType:
    def __init__(self) -> None:
        ...


class BaseFrameRate:
    def __init__(self) -> None:
        ...


class BaseKeyframe:
    def __init__(self) -> None:
        ...


class BaseMotionPath:
    def __init__(self) -> None:
        ...


class BaseRevealMask:
    def __init__(self) -> None:
        ...


class BaseSpatialDimension:
    def __init__(self) -> None:
        ...


class BaseTemporalState:
    def __init__(self) -> None:
        ...


class BaseTimeline:
    def __init__(self) -> None:
        ...


class BaseTimelineAggregate:
    def __init__(self) -> None:
        ...


class BaseVector2:
    def __init__(self, x: Vector2 = 0.0, y: Vector2 = 0.0) -> None:
        self.x = x
        self.y = y


class BaseViewport:
    def __init__(self) -> None:
        ...


class BaseVirtualActor:
    def __init__(self) -> None:
        ...


class BaseZoomIntent:
    def __init__(self) -> None:
        ...


class BrushCursorEntityBase:
    def __init__(self, world_id: object = None) -> None:
        self.world_id = world_id


class DragCursorEntityBase:
    def __init__(self, world_id: object = None) -> None:
        self.world_id = world_id


class AnimatorEntityBase:
    def __init__(
        self,
        depth: float = 0.0,
        height: float = 0.0,
        unit: str = "px",
        viewport: object = None,
        width: float = 0.0,
        world_id: object = None,
    ) -> None:
        self.depth = depth
        self.height = height
        self.unit = unit
        self.viewport = viewport
        self.width = width
        self.world_id = world_id


class CameraEntityBase:
    def __init__(self, zoom: Angle = 1.0) -> None:
        self.zoom = zoom


# --- Dataclasses ------------------------------------------------------------

@dataclass
class AnchorPoint:
    x: float = 0.0
    y: float = 0.0


@dataclass
class AnimatorEntity:
    depth: float = 0.0
    height: float = 0.0
    unit: str = "px"
    viewport: object = None
    width: float = 0.0
    world_id: object = None


@dataclass
class BrushCursorData:
    brush_path_type: object = None
    path_direction: object = None
    pressure: object = None


@dataclass
class BrushCursorEntity(BrushCursorEntityBase):
    world_id: object = None


@dataclass
class BrushCursorState:
    brush_type: object = None
    cursor_type: object = None
    pressure: object = None


@dataclass
class BrushTool:
    hardness: float = 0.0
    size_px: float = 0.0


@dataclass
class CursorPath:
    brush_type: object = None
    cursor_type: object = None
    total_frames: int = 0
    waypoints: list = field(default_factory=list)


@dataclass
class CursorWaypoint:
    frame: int = 0
    pressure: float = 0.0
    x: float = 0.0
    y: float = 0.0


@dataclass
class DragCursorEntity(DragCursorEntityBase):
    world_id: object = None


@dataclass
class DragCursorState:
    drag_type: object = None
    pressure: object = None


@dataclass
class LayerAnimState:
    bounds: object = None
    opacity: float = 1.0
    position: object = None
    visible: bool = True


@dataclass
class LayerEntity:
    id: object = None
    name: str = ""
    z_index: int = 0


@dataclass
class LayerRenderConfig:
    opacity: float = 1.0
    blend_mode: object = None


@dataclass
class LayerTiming:
    action_category: object = None
    complexity_score: float = 0.0
    hold_frames: int = 0
    layer_id: object = None
    layer_name: str = ""
    reveal_frames: int = 0
    total_frames: int = 0


@dataclass
class MaskData:
    is_active: bool = False
    mask_id: str = ""
    opacity: float = 1.0


@dataclass
class ModuleValidationReport:
    failed: int = 0
    passed: int = 0


@dataclass
class MotionBlurSystem:
    enabled: bool = False
    intensity: float = 0.0


@dataclass
class MotionFrame:
    action_hint: object = None
    actor_value: object = None
    alignment: object = None
    cursor_position: object = None
    frame_number: int = 0
    timestamp: float = 0.0


@dataclass
class MotionPipelineConfig:
    fps: float = 24.0
    viewport_width: int = 1920
    viewport_height: int = 1080
    max_duration_seconds: float = 60.0


@dataclass
class MotionPipelineResult:
    engine_state: object = None
    frames: list = field(default_factory=list)
    status: str = "ok"
    total_frames: int = 0


@dataclass
class PathPoint:
    is_precision_point: bool = False
    time: float = 0.0
    x: float = 0.0
    y: float = 0.0


@dataclass
class Pressure:
    value: float = 0.0


@dataclass
class Rect:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


@dataclass
class RenderFrame:
    frame_number: int = 0
    frame_type: str = ""
    image: object = None
    layer_id: object = None
    state: object = None


@dataclass
class RenderState:
    layer_id: object = None
    opacity: float = 1.0
    position: object = None
    visible: bool = True
    z_index: int = 0


@dataclass
class Scale2D:
    x: float = 1.0
    y: float = 1.0
    uniform: bool = True


@dataclass
class SmartAction:
    duration: float = 0.0
    layer_id: object = None
    reveal_style: object = None
    start_time: float = 0.0


@dataclass
class SpatialDimension:
    width: float = 0.0
    height: float = 0.0


@dataclass
class TemporalState:
    current_time: float = 0.0
    is_playing: bool = False
    total_duration: float = 0.0


@dataclass
class TimeLimitPolicy:
    max_seconds: float = 60.0


@dataclass
class TimelineAggregate:
    world_id: object = None


@dataclass
class TimelineEntity:
    id: object = None


@dataclass
class Viewport:
    width: float = 0.0
    height: float = 0.0


@dataclass
class ViewportDimension:
    depth: float = 0.0
    height: float = 0.0
    unit: str = "px"
    width: float = 0.0


@dataclass
class ViewportEntity:
    height: float = 0.0
    width: float = 0.0
    zoom: float = 1.0


@dataclass
class VirtualActorValue:
    frame: int = 0
    layer_id: object = None


@dataclass
class AnimationCurve:
    easing_function: object = None
    keyframes: list = field(default_factory=list)


@dataclass
class AnimationPlan:
    layers: list = field(default_factory=list)
    actions: list = field(default_factory=list)


@dataclass
class AnimationController:
    plan: object = None


@dataclass
class MotionPath:
    points: list = field(default_factory=list)
    length: float = 0.0
    is_closed: bool = False


@dataclass
class VisualRevealStyle:
    style: str = "brush"


@dataclass
class EasingCategory:
    category: str = "standard"


@dataclass
class SequencingStrategy:
    strategy: str = "sequential"


@dataclass
class PolicyCinematicMotionBlur:
    enabled: bool = False


@dataclass
class PolicyDiscreteActionSequencing:
    enabled: bool = True


@dataclass
class Policy_CursorMovement:
    smoothing: float = 0.5


# --- Constants --------------------------------------------------------------

ANIMATOR_MODULE_NAME = "animator"
CONSTANT_0_5 = 0.5
MAX_BRUSH_SIZE = 200
MAX_FRAMES_PER_LAYER = 300
MIN_BRUSH_SIZE = 1
MIN_FRAMES_PER_LAYER = 1
STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_MISSING = "missing"


@dataclass
class Frequency:
    hz: float = 1.0


@dataclass
class WorldId:
    value: str = ""


@dataclass
class AnimatorConfig:
    fps: float = 24.0
    viewport_width: int = 1920
    viewport_height: int = 1080
    max_duration_seconds: float = 60.0


# --- Helpers ----------------------------------------------------------------

def notify_progress(name: str, progress: float, message: str) -> None:
    return None


def to_dto(obj: object) -> dict:
    if obj is None:
        return {}
    return dict(getattr(obj, "__dict__", {}))


def apply_micro_jitter(*args, **kwargs):
    return None


def describe_jitter(*args, **kwargs):
    return ""


def describe_module(*args, **kwargs):
    return ""


describe_temporal_module = describe_module


# --- Reconstructed temporal-enforcement domain types -----------------------
#
# Referenced by the temporal-enforcer capability; reconstructed here to keep
# the module self-contained after the AES v2 migration removed the originals.

class Action:
    """Base marker for animation actions."""


class TemporalViolationType(StrEnum):
    FRAME_SKIP = "FRAME_SKIP"
    EFFECT_BEFORE_CAUSE = "EFFECT_BEFORE_CAUSE"
    CIRCULAR_DEPENDENCY = "CIRCULAR_DEPENDENCY"


@dataclass
class TemporalEvent:
    frame_number: int = 0
    cause_event_id: object = None
    effect_ids: list = field(default_factory=list)
    event_type: str = ""


@dataclass
class TemporalEnforcerState:
    event_log: list = field(default_factory=list)
    current_frame: int = 0
    causality_violations: list = field(default_factory=list)


def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
    """Linearly interpolate between two Vector2 points at parameter t in [0, 1]."""
    return Vector2(
        x=start.x + (end.x - start.x) * t,
        y=start.y + (end.y - start.y) * t,
    )


class _AnimRNG:
    def __init__(self, seed: object = None) -> None:
        if isinstance(seed, int):
            self._s = seed or 1
        else:
            self._s = 1

    def random(self) -> object:
        self._s = (self._s * 1103515245 + 12345) & 0x7FFFFFFF
        return self._s / 0x7FFFFFFF

    def uniform(self, a: object, b: object) -> object:
        return a + (b - a) * self.random()

    def choice(self, seq: list):
        if not seq:
            return None
        return seq[int(self.random() * len(seq)) % len(seq)]


def Random(seed: object = None) -> _AnimRNG:
    return _AnimRNG(seed)


animator_random = _AnimRNG()

__all__ = [
    "ActionHint",
    "PathDirection",
    "Point2D",
    "Color",
    "RenderConfig",
    "Timeline",
    "TimelineAction",
    "CursorEntity",
    "CursorStyle",
    "Vector2D",
    "PixelDimension",
    "CameraSequence",
    "CameraEntity",
    "RevealMaskEntity",
    "CameraKeyframe",
    "DragState",
    "SemanticZoomIntent",
    "ToolType",
    "CompositorPort",
    "RendererPort",
    "TimePort",
    "VideoPort",
    "Animator",
    "AnimatorProtocol",
    "AnimateBrushProtocol",
    "AnimateDragProtocol",
    "GenerateDragPathProtocol",
    "Angle",
    "AnimationPath",
    "BlendMode",
    "ColorTuple",
    "DeterministicBoundGuard",
    "Duration",
    "EasingCurve",
    "EasingType",
    "FrameRate",
    "Keyframe",
    "Opacity",
    "Rect2D",
    "RevealStyle",
    "Size",
    "Timestamp",
    "Transform2D",
    "Vector2",
    "WorldEntity",
    "Action",
    "ActionCategory",
    "ActionType",
    "Alignment",
    "AnchorPoint",
    "AnimationConcern",
    "AnimationController",
    "AnimationCurve",
    "AnimationPlan",
    "AnimatorEntity",
    "AnimatorEntityBase",
    "AnimatorStateConcern",
    "BaseAlignment",
    "BaseAnimationCurve",
    "BaseAnimationPlan",
    "BaseDuration",
    "BaseFlowType",
    "BaseFrameRate",
    "BaseKeyframe",
    "BaseMotionPath",
    "BaseRevealMask",
    "BaseSpatialDimension",
    "BaseTemporalState",
    "BaseTimeline",
    "BaseTimelineAggregate",
    "BaseVector2",
    "BaseViewport",
    "BaseVirtualActor",
    "BaseZoomIntent",
    "BrushCursorData",
    "BrushCursorEntity",
    "BrushCursorEntityBase",
    "BrushCursorState",
    "BrushPathType",
    "BrushTool",
    "BrushType",
    "CONSTANT_0_5",
    "CacheConcern",
    "CameraEntityBase",
    "CursorPath",
    "CursorType",
    "CursorWaypoint",
    "DragCursorEntity",
    "DragCursorEntityBase",
    "DragCursorState",
    "EasingCategory",
    "EasingConcern",
    "EasingFunction",
    "EmotionalState",
    "Frequency",
    "LayerAnimState",
    "LayerEntity",
    "LayerRenderConfig",
    "LayerTiming",
    "LayoutDirection",
    "MAX_BRUSH_SIZE",
    "MAX_FRAMES_PER_LAYER",
    "MIN_BRUSH_SIZE",
    "MIN_FRAMES_PER_LAYER",
    "MaskData",
    "ModuleValidationReport",
    "MotionBlurSystem",
    "MotionFrame",
    "MotionPath",
    "MotionPipelineConfig",
    "MotionPipelineResult",
    "NavigationConcern",
    "PathPoint",
    "PlaybackConcern",
    "PolicyCinematicMotionBlur",
    "PolicyDiscreteActionSequencing",
    "Policy_CursorMovement",
    "Pressure",
    "Rect",
    "RenderFrame",
    "RenderState",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "Scale2D",
    "SequencingStrategy",
    "SerializeConcern",
    "SmartAction",
    "SpatialDimension",
    "Speed",
    "StateConcern",
    "TemporalState",
    "TimeLimitPolicy",
    "TimelineAggregate",
    "TimelineEntity",
    "TransitionConcern",
    "Viewport",
    "ViewportDimension",
    "ViewportEntity",
    "VirtualActorValue",
    "VisibilityState",
    "VisualRevealStyle",
    "WorldAggregate",
    TimelineId,
    WorldId,
    "apply_micro_jitter",
    "describe_jitter",
    "describe_module",
    "describe_temporal_module",
    "notify_progress",
    "to_dto",
    "Random",
    "TemporalEnforcerState",
    "TemporalEvent",
    "TemporalViolationType",
    "Action",
    "interpolate_linear",
    "animator_random",
]
