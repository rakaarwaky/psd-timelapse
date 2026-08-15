# PURPOSE: Animator domain value-objects, entities and base classes (taxonomy layer).

from dataclasses import dataclass, field

from ..common.taxonomy_base_vo import ToolType
from ..common.taxonomy_common_vo import Vector2
from .taxonomy_animator_vo import ActionCategory, BrushPathType, VisibilityState

_COMPATIBILITY_EXPORTS = (ActionCategory, BrushPathType, VisibilityState, ToolType)
__all__ = [*(export.__name__ for export in _COMPATIBILITY_EXPORTS), "Action"]


# --- Base classes (used by validation/cross-layer) ---


class BaseDuration:
    def __init__(self, seconds: float = 0.0) -> None:
        self.seconds = seconds


class BaseRevealMask:
    def __init__(self) -> None:
        ...


class BaseTimelineAggregate:
    def __init__(self) -> None:
        ...


class BrushCursorEntityBase:
    def __init__(self, world_id: object = None) -> None:
        self.world_id = world_id
        self.diameter: float = 0.0
        self.effective_radius: float = 0.0
        self.effective_opacity: float = 1.0
        self.is_active: bool = False
        self.is_painting: bool = False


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
    def __init__(self, zoom: float = 1.0) -> None:
        self.zoom = zoom


# --- Dataclasses ---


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

    def get_layer_state(self, layer_id: str) -> object | None:
        return None


@dataclass
class BrushCursorData:
    brush_path_type: object = None
    path_direction: object = None
    pressure: object = None


@dataclass
class BrushCursorEntity:
    world_id: object = None
    is_active: bool = False
    is_painting: bool = False
    diameter: float = 0.0
    effective_radius: float = 0.0
    effective_opacity: float = 1.0
    position_tuple: tuple = (0, 0)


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
class DragCursorEntity:
    world_id: object = None
    is_active: bool = False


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
    brush_size: float = 0.0
    path: object = None
    brush_position: object = None
    reveal_progress: float = 0.0
    velocity: object = None
    active_action_type: object = None
    reveal_direction: str = "horizontal"


@dataclass
class LayerEntity:
    id: object = None
    name: str = ""
    z_index: int = 0
    visible: bool = True
    bounds: object = None
    center: object = None
    opacity: object = None
    action_hint: object = None
    blend_mode: object = None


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
    module_name: str = ""
    passed_checks: int = 0
    failed_checks: int = 0
    errors: list = field(default_factory=list)
    checks: dict = field(default_factory=dict)

    @classmethod
    def passed(
        cls, module_name: str, checks: dict | None = None
    ) -> "ModuleValidationReport":
        return cls(module_name=module_name, passed_checks=1, checks=checks or {})

    @classmethod
    def failed(
        cls,
        module_name: str,
        errors: list | None = None,
        checks: dict | None = None,
    ) -> "ModuleValidationReport":
        return cls(module_name=module_name, failed_checks=1, errors=errors or [], checks=checks or {})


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

    def center(self) -> Vector2:
        return Vector2(self.x + self.width / 2, self.y + self.height / 2)

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def right(self) -> float:
        return self.x + self.width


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

    @property
    def is_uniform(self) -> bool:
        return abs(self.x - self.y) < 0.001

    @classmethod
    def uniform(cls, value: float) -> "Scale2D":
        return cls(x=value, y=value)


@dataclass
class SmartAction:
    duration: float = 0.0
    layer_id: object = None
    reveal_style: object = None
    start_time: float = 0.0


@dataclass
class SpatialCoordinate:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass
class SpatialDimension:
    width: float = 0.0
    height: float = 0.0
    depth: float = 0.0
    unit: str = "px"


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
    duration: object = None
    frame_rate: object = None
    actions: list = field(default_factory=list)


@dataclass
class TimelineEntity:
    id: object = None
    total_duration: float = 0.0
    actions: list = field(default_factory=list)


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
    duration: object = None
    frame_rate: int = 24
    motion_paths: dict = field(default_factory=dict)


@dataclass
class AnimationController:
    plan: object = None


@dataclass
class MotionPath:
    points: list = field(default_factory=list)
    length: float = 0.0
    is_closed: bool = False
    duration: object = None
    keyframes: list = field(default_factory=list)


@dataclass
class VisualRevealStyle:
    style: str = "brush"


@dataclass
class PolicyCinematicMotionBlur:
    enabled: bool = False
    max_intensity: float = 1.0


@dataclass
class PolicyDiscreteActionSequencing:
    enabled: bool = True


@dataclass
class WorldId:
    value: str = ""


# Compatibility alias for consumers that still use the older Action name.
Action = SmartAction


@dataclass
class AnimatorConfig:
    fps: float = 24.0
    viewport_width: int = 1920
    viewport_height: int = 1080
    max_duration_seconds: float = 60.0


# --- Constants ---

ANIMATOR_MODULE_NAME = "animator"
CONSTANT_0_5 = 0.5
MAX_BRUSH_SIZE = 200
MAX_FRAMES_PER_LAYER = 300
MIN_BRUSH_SIZE = 1
MIN_FRAMES_PER_LAYER = 1
STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_MISSING = "missing"
