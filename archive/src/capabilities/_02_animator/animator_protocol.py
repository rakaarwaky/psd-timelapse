"""
AnimatorProtocol: Taxonomy Interface for Animator Module.

"Menteri Dalam Negeri" (Minister of Internal Affairs) for Animator Capability.
This module acts as a facade/protocol for all Taxonomy entities and value objects
required by Animator capability.
"""

from src.core._01_taxonomy._01_value_objects._00_primitives.action_types import (
    ActionType as Action,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.drag_state import (
    DragState,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.geometry import (
    BaseAlignment,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    TimelineId,
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.motion_path import PathPoint
from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.temporal import (
    BaseDuration,
    BaseFlowType,
    BaseFrameRate,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.timestamp import (
    Timestamp,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    BaseVector2,
    Point2D,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Vector2D as Vector2,
)
from src.core._01_taxonomy._01_value_objects._01_geometry import (
    Alignment,
    AnchorPoint,
    Angle,
    LayoutDirection,
    PixelDimension,
    Rect2D,
    Scale2D,
    Size,
    Speed,
    Transform2D,
    Vector2D,
)
from src.core._01_taxonomy._01_value_objects._02_visual import (
    BlendMode,
    Color,
    Opacity,
)
from src.core._01_taxonomy._01_value_objects._02_visual.brush_tool_value import (
    BrushTool,
)

# Visual Imports
from src.core._01_taxonomy._01_value_objects._02_visual.color import (
    ColorTuple,
)
from src.core._01_taxonomy._01_value_objects._02_visual.cursor_style import (
    CursorStyle,
)

# Policy Imports
from src.core._01_taxonomy._01_value_objects._02_visual.motion_blur import (
    MotionBlurSystem,
    PolicyCinematicMotionBlur,
)
from src.core._01_taxonomy._01_value_objects._02_visual.visibility_state_value import (
    VisibilityState,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.animation_path_value import (
    AnimationPath,
)

# Spatial Imports
from src.core._01_taxonomy._01_value_objects._03_spatial.cursor_path import (
    CursorPath,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.cursor_waypoint import (
    CursorWaypoint,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.deterministic_bound_guard import (
    DeterministicBoundGuard,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    BaseSpatialDimension,
    SpatialDimension,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    BaseViewport,
    Viewport as ViewportEntity,
)
from src.core._01_taxonomy._01_value_objects._04_temporal import (
    Duration,
    FrameRate,
    SequencingStrategy,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.animation_curve import (
    AnimationCurve,
)

# Additional Temporal Imports
from src.core._01_taxonomy._01_value_objects._04_temporal.animation_keyframe import (
    BaseKeyframe,  # This might be concrete
    Keyframe,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.animation_plan import (
    AnimationPlan,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_curve_value import (
    EasingCurve,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_type import EasingType
from src.core._01_taxonomy._01_value_objects._04_temporal.frequency import (
    Frequency,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.layer_timing import (
    LayerTiming,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_engine import (
    describe_module,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_motion_path import (
    MotionPath,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_state import (
    TemporalState,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_types import (
    BaseAnimationCurve,
    BaseAnimationPlan,
    BaseMotionPath,
    BaseTemporalState,
    EasingCategory,
    EasingFunction,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.mask_data import (
    MaskData,
)

# Additional Narrative/Planning Imports
from src.core._01_taxonomy._01_value_objects._06_narrative.pre_production import (
    Timeline,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.pre_production_types import (
    BaseTimeline,
    BaseTimelineAggregate,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.actor import (
    BaseVirtualActor,
    VirtualActorValue,
)

# Mechanic Imports
from src.core._01_taxonomy._01_value_objects._08_mechanics.emotional_state import (
    EmotionalState,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.motion_pipeline_config import (
    MotionPipelineConfig,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.motion_pipeline_result import (
    MotionPipelineResult,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.pressure import (
    Pressure,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.semantic_zoom_types import (
    BaseZoomIntent as SemanticZoomIntent,
)
from src.core._01_taxonomy._01_value_objects._09_animation.action_category_value import (
    ActionCategory,
)
from src.core._01_taxonomy._01_value_objects._09_animation.action_hint_value import (
    ActionHint,
)
from src.core._01_taxonomy._01_value_objects._09_animation.action_type_value import (
    RevealStyle,
)
from src.core._01_taxonomy._01_value_objects._09_animation.animator_constants import (
    ANIMATOR_MODULE_NAME,
    CONSTANT_0_5,
    MAX_BRUSH_SIZE,
    MAX_FRAMES_PER_LAYER,
    MIN_BRUSH_SIZE,
    MIN_FRAMES_PER_LAYER,
)
from src.core._01_taxonomy._01_value_objects._09_animation.brush_cursor_data import (
    BrushCursorData,
)
from src.core._01_taxonomy._01_value_objects._09_animation.brush_path_type_value import (
    BrushPathType,
)

# Concern/Marker Imports
from src.core._01_taxonomy._01_value_objects._09_animation.brush_type_value import (
    BrushType,
)
from src.core._01_taxonomy._01_value_objects._09_animation.layer_anim_state import (
    LayerAnimState,
)
from src.core._01_taxonomy._01_value_objects._09_animation.motion_data import (
    MotionFrame,
)
from src.core._01_taxonomy._01_value_objects._09_animation.path_direction_value import (
    PathDirection,
)
from src.core._01_taxonomy._01_value_objects._09_animation.render_frame_value import (
    RenderFrame,
)
from src.core._01_taxonomy._01_value_objects._09_animation.render_state_value import (
    RenderState,
)
from src.core._01_taxonomy._01_value_objects._09_animation.smart_action_value import (
    SmartAction,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction,
)
from src.core._01_taxonomy._01_value_objects._09_animation.tool_type_value import (
    ToolType,
)

# Config Imports
from src.core._01_taxonomy._01_value_objects._10_config.animator_config_value import (
    AnimatorConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.engine_state import (
    EngineState,
)
from src.core._01_taxonomy._01_value_objects._10_config.layer_render_config import (
    LayerRenderConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
    RenderConfig,
)

# Entity Imports
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity
from src.core._01_taxonomy._02_entities._04_camera._navigation_concern import (
    NavigationConcern,
)
from src.core._01_taxonomy._02_entities._04_camera.camera_data import (
    CameraKeyframe,
    CameraSequence,
)

# Actual Entities (implemented)
from src.core._01_taxonomy._02_entities._04_camera.entity import CameraEntity
from src.core._01_taxonomy._02_entities._04_camera.entity import (
    CameraEntity as CameraEntityBase,
)
from src.core._01_taxonomy._02_entities._05_brush.entity import (
    AnimationConcern,
    BrushCursorEntity,
    BrushCursorEntityBase,
    CursorEntity,
    DragCursorEntity,
    DragCursorEntityBase,
)
from src.core._01_taxonomy._02_entities._06_animator._cache_concern import (
    CacheConcern,
)
from src.core._01_taxonomy._02_entities._06_animator._easing_concern import (
    EasingConcern,
)
from src.core._01_taxonomy._02_entities._06_animator._playback_concern import (
    PlaybackConcern,
)
from src.core._01_taxonomy._02_entities._06_animator._serialize_concern import (
    SerializeConcern,
)
from src.core._01_taxonomy._02_entities._06_animator._state_concern import (
    AnimatorStateConcern as StateConcern,
)
from src.core._01_taxonomy._02_entities._06_animator._transition_concern import (
    TransitionConcern,
)
from src.core._01_taxonomy._02_entities._06_animator.entity import (
    AnimatorEntity,
)
from src.core._01_taxonomy._02_entities._06_animator.entity import (
    AnimatorEntity as Animator,
)
from src.core._01_taxonomy._02_entities._06_animator.entity import (
    AnimatorEntity as AnimatorEntityBase,
)
from src.core._01_taxonomy._02_entities._06_animator.jitter_engine import (
    apply_micro_jitter,
    describe_jitter,
)
from src.core._01_taxonomy._02_entities._08_visual.reveal_mask import (
    BaseRevealMask,
    RevealMaskEntity,
    VisualRevealStyle,
)
from src.core._01_taxonomy._03_aggregates._00_world import (
    WorldAggregate as WorldEntity,
)

# Aggregate Imports
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate,
    TimelineEntity,
)

# Port Imports
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort as RendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.overlay_port import (
    CursorType,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import (
    VideoPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import (
    TimePort,
)
from src.core._01_taxonomy._05_contracts._03_protocols.animator_protocol import (
    AnimatorProtocol,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_DiscreteActionSequencing import (
    PolicyDiscreteActionSequencing,
)
from src.core._01_taxonomy._08_policies.Policy_PerfectPathing import (
    Policy_CursorMovement,
)
from src.core._02_capabilities._05_system._07_logic.policy_time_limit import (
    TimeLimitPolicy,
)

# Aliases for Cursor States (Satisfy Protocol)
BrushCursorState = BrushCursorData
DragCursorState = DragState

# Temporal module descriptor dipertahankan untuk kompatibilitas lama.
describe_temporal_module = describe_module

# Placeholder naming constants until canonical taxonomy module names are finalized.
CURSOR_MODULE_NAME = "cursor"
REVEAL_MODULE_NAME = "reveal"
TIMELINE_MODULE_NAME = "timeline"
ANIMATION_MODULE_NAME = "animation"


__all__ = [
    "ANIMATION_MODULE_NAME",
    "ANIMATOR_MODULE_NAME",
    "CURSOR_MODULE_NAME",
    "REVEAL_MODULE_NAME",
    "TIMELINE_MODULE_NAME",
    "Action",
    "ActionCategory",
    "ActionHint",
    "Alignment",
    "AnchorPoint",
    "Angle",
    "AnimationConcern",
    "AnimationCurve",
    "AnimationPath",
    "AnimationPlan",
    "Animator",
    "AnimatorConfig",
    "AnimatorEntity",
    "AnimatorEntityBase",
    "AnimatorProtocol",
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
    "BlendMode",
    "BrushCursorData",
    "BrushCursorEntity",
    "BrushCursorEntityBase",
    "BrushCursorState",
    "BrushPathType",
    "BrushTool",
    "BrushType",
    "CacheConcern",
    "CameraEntity",
    "CameraEntityBase",
    "CameraKeyframe",
    "CameraSequence",
    "Color",
    "ColorTuple",
    "CompositorPort",
    "CONSTANT_0_5",
    "CursorPath",
    "CursorStyle",
    "CursorType",
    "CursorWaypoint",
    "DeterministicBoundGuard",
    "DragCursorEntity",
    "DragCursorEntityBase",
    "DragCursorState",
    "DragState",
    "Duration",
    "EasingCategory",
    "EasingConcern",
    "EasingCurve",
    "EasingFunction",
    "EasingType",
    "EmotionalState",
    "EngineState",
    "FrameRate",
    "Frequency",
    "Keyframe",
    "LayerAnimState",
    "LayerEntity",
    "LayerRenderConfig",
    "LayerTiming",
    "LayoutDirection",
    "MaskData",
    "MAX_BRUSH_SIZE",
    "MAX_FRAMES_PER_LAYER",
    "MIN_BRUSH_SIZE",
    "MIN_FRAMES_PER_LAYER",
    "MotionBlurSystem",
    "MotionFrame",
    "MotionPath",
    "MotionPipelineConfig",
    "MotionPipelineResult",
    "ModuleValidationReport",
    "NavigationConcern",
    "Opacity",
    "PathDirection",
    "PathPoint",
    "PixelDimension",
    "PlaybackConcern",
    "Point2D",
    "PolicyCinematicMotionBlur",
    "PolicyDiscreteActionSequencing",
    "Policy_CursorMovement",
    "Pressure",
    "Rect2D",
    "RenderConfig",
    "RenderFrame",
    "RenderState",
    "RendererPort",
    "RevealMaskEntity",
    "RevealStyle",
    "Scale2D",
    "SemanticZoomIntent",
    "SerializeConcern",
    "SequencingStrategy",
    "Size",
    "SmartAction",
    "SpatialDimension",
    "Speed",
    "StateConcern",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "TemporalState",
    "Timeline",
    "TimelineAction",
    "TimelineAggregate",
    "TimelineEntity",
    "TimelineId",
    "TimeLimitPolicy",
    "TimePort",
    "Timestamp",
    "ToolType",
    "Transform2D",
    "TransitionConcern",
    "Vector2",
    "Vector2D",
    "VideoPort",
    "ViewportEntity",
    "VirtualActorValue",
    "VisibilityState",
    "VisualRevealStyle",
    "WorldEntity",
    "WorldId",
    "apply_micro_jitter",
    "describe_jitter",
    "describe_module",
    "describe_temporal_module",
    "CursorEntity",
]
