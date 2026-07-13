# PURPOSE: Animator domain value-objects, entities and base classes (taxonomy layer).

from dataclasses import dataclass, field

from ..common.taxonomy_common_vo import (
    Angle,
    Duration,
    Vector2,
)
from ..common.taxonomy_base_vo import ToolType
from .taxonomy_animator_vo import ActionCategory, BrushPathType, EmotionalState, TemporalViolationType, VisibilityState
from .taxonomy_animator_temporal_vo import Action, TemporalEnforcerState, TemporalEvent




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
