"""
Module: src/bootstrap/_03_testing/test_bootstrap.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

from datetime import datetime
from uuid import uuid4

# ============================================================
# PROTOCOLS (Clean Architecture Facades)
# ============================================================
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    LayerId,
    Uuid,
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identity_status import (
    IdentityStatus,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.psd import (
    LayerKind as LayerType,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    ResultBox,
)
from src.core._01_taxonomy._01_value_objects._01_geometry.transform import (
    Transform2D as Transform,
)
from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import OverlayMode
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    Viewport as RealViewport,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.animation_plan import (
    AnimationPlan,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_curve_value import (
    EasingCurve as RealEasingCurve,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_type import (
    EasingType,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.layer_analysis import (
    LayerAnalysis,
)
from src.core._01_taxonomy._01_value_objects._09_animation.render_state_value import (
    RenderState,
)
from src.core._01_taxonomy._02_entities._01_identity.persistent_identity import (
    IdentityMetadata,
)
from src.core._01_taxonomy._02_entities._01_identity.persistent_identity import (
    PersistentIdentity as RealPersistentIdentity,
)
from src.core._01_taxonomy._02_entities._06_animator import (
    AnimatorEntity as RealAnimatorEntity,
)
from src.core._01_taxonomy._02_entities._06_animator._state_concern import (
    AnimatorStateHelper,
)
from src.core._01_taxonomy._03_aggregates._00_world import (
    WorldAggregate as RealWorldAggregate,
)
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate as RealTimelineAggregate,
)
from src.core._01_taxonomy._03_aggregates._03_scene.aggregate import (
    SceneAggregate as RealSceneAggregate,
)
from src.core._02_capabilities._01_scripting.scripting_agent import (
    ScriptingAgent,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    Action as ScriptingAction,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    ActionHint,
    CameraAction,
    LayerEntity,
    SmartAction,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    ActionType as ScriptingActionType,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    AssetType as RealAssetType,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    CameraEntity as RealCameraEntity,
)
from src.core._02_capabilities._02_animator._05_strategies.animate_brush import (
    animate_brush,
)
from src.core._02_capabilities._02_animator._05_strategies.animate_drag import (
    animate_drag,
)
from src.core._02_capabilities._02_animator.animator_agent import (
    AnimatorAgent,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)
from src.core._02_capabilities._03_compositor._09_compose.compositor_module import (
    FrameCompositor,
)
from src.core._02_capabilities._03_compositor.compositor_agent import (
    CompositorAgent,
)
from src.core._02_capabilities._04_rendering._03_engines.director_engine_module import (
    DirectorEngine,
)
from src.core._02_capabilities._04_rendering._03_engines.producer_engine import (
    ProducerEngine,
)
from src.core._02_capabilities._04_rendering._05_logic.execute_cpu_render import (
    execute_cpu_render,
)
from src.core._02_capabilities._04_rendering._05_logic.execute_gpu_render import (
    execute_gpu_render,
)
from src.core._02_capabilities._04_rendering._04_pipelines.layer_render_pipeline_module import (
    LayerRenderPipeline,
)
from src.core._02_capabilities._04_rendering._04_pipelines.pipeline_manager_module import (
    PipelineManager,
)
from src.core._02_capabilities._04_rendering._07_services.layer_animation_service_module import (
    LayerAnimationService,
)
from src.core._02_capabilities._04_rendering.rendering_agent import (
    RenderingAgent,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    BlendMode,
    Color,
    CompositorManifest,
    Duration,
    EngineProgress,
    FrameRate,
    LayerManifest,
    LayerRenderConfig,
    MediaOutputPath,
    ProducerConfig,
    RenderConfig,
    SequencingStrategy,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    Resolution as RealResolution,
)
from src.core._02_capabilities._05_system._04_io.media_output_service import (
    MediaOutputService,
)
from src.core._02_capabilities._05_system._06_mappers.coordinate_mapper import (
    CoordinateMapper,
)
from src.core._02_capabilities._05_system._06_mappers.create_coordinate_mapper import (
    create_auto_fit_mapper,
    create_coordinate_mapper,
    create_for_world,
)
from src.core._02_capabilities._05_system.system_agent import (
    SystemAgent,
)
from src.core._02_capabilities._05_system.system_protocol import (
    AssetProviderPort,
    BaseEntity,
    CompositorPort,
    FileSystemPort,
    GpuRendererPort,
    LoggerPort,
    MediaOutputConfig,
    NotificationPort,
    ProjectManifest,
    RandomPort,
    Rect,
    TimePort,
    VideoPort,
    ZIndex,
    ZLayer,
)
from src.core._02_capabilities._05_system.system_protocol import (
    PsdInputPort as PsdPort,
)
from src.infrastructure._03_external._01_render.Adapter_Pillow_Backend import (
    CpuBackendAdapter,
)
from src.infrastructure._03_external._01_render.Adapter_Video_FFmpeg import (
    FFmpegVideoAdapter as RealFFmpegVideoAdapter,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_UI import (
    AdapterPillowUI,
)

# ============================================================
# COMPATIBILITY & MISSING LOGIC (SHIMS)
# ============================================================


# Helper for Identity
def create_legacy_identity(
    name: str, category: str = "legacy"
) -> RealPersistentIdentity:
    return RealPersistentIdentity(
        uuid=Uuid(uuid4()),
        name=name,
        category=category,
        status=IdentityStatus.ACTIVE,
        metadata=IdentityMetadata(
            created_at=datetime.now(), updated_at=datetime.now(), version=1
        ),
    )


PersistentIdentity = create_legacy_identity

# Types
Resolution = RealResolution
ActionType = ScriptingActionType
Action = ScriptingAction
AssetType = RealAssetType


# Easing Curve Bridge
EasingCurve = RealEasingCurve


# Removed EasingCurve_shim as logic moved to Taxonomy


# Aggregate Bridges (Pure structural mapping)
class SceneEntity(RealSceneAggregate):
    def __init__(self, *args, **kwargs):
        identity = kwargs.get("identity")
        if identity is None:
            identity = create_legacy_identity("LegacyScene")
        super().__init__(identity=identity)


TimelineEntity = RealTimelineAggregate
TimelineAggregate = RealTimelineAggregate
Timeline = RealTimelineAggregate


class CameraEntity(RealCameraEntity):
    def __init__(self, world_id=None, zoom=None, **kwargs):
        if world_id is None:
            world_id = WorldId("LegacyWorld")
        if zoom is not None and "zoom_level" not in kwargs:
            kwargs["zoom_level"] = zoom
        super().__init__(world_id=world_id, **kwargs)


# World Entity Compatibility
class WorldEntity(RealWorldAggregate):
    def __init__(
        self,
        width=800,
        height=600,
        scene=None,
        resolution=None,
        identity=None,
        **kwargs,
    ):
        if resolution is None:
            resolution = RealResolution(width=width, height=height)
        if identity is None:
            identity = create_legacy_identity("LegacyWorld")

        timeline = kwargs.pop("timeline", None)
        if timeline is None:
            timeline = TimelineEntity(world_id=WorldId(str(identity.uuid)))

        super().__init__(
            resolution=resolution,
            identity=identity,
            scene=scene,
            timeline=timeline,
            **kwargs,
        )

    @property
    def center(self) -> Vector2:
        return Vector2(x=self.width / 2, y=self.height / 2)


# Viewport Bridge
class ViewportEntity(RealViewport):
    def __init__(self, *args, **kwargs):
        # Default initialization for tests providing minimal arguments
        id = kwargs.get("id", "viewport_test")
        position = kwargs.get("position", Vector2(0, 0))

        dimensions = None
        # Handle positional args based on legacy test patterns
        if len(args) == 2 and isinstance(args[0], (int, float)):  # (width, height)
            dimensions = SpatialDimension(
                width=args[0], height=args[1], depth=0, unit="px"
            )

        # Handle keyword arguments from modern test patterns
        output_width = kwargs.get("output_width")
        output_height = kwargs.get("output_height")
        if output_width is not None and output_height is not None:
            dimensions = SpatialDimension(
                width=output_width, height=output_height, depth=0, unit="px"
            )

        dimensions = kwargs.get("dimensions", dimensions)
        if dimensions is None:
            dimensions = SpatialDimension(width=1080, height=1920, depth=0, unit="px")

        zoom_level = kwargs.get("zoom_level", 1.0)
        coordinate_space = kwargs.get("coordinate_space", "screen")
        constraints = kwargs.get("constraints", [])
        children = kwargs.get("children", [])

        super().__init__(
            id=id,
            position=position,
            dimensions=dimensions,
            zoom_level=zoom_level,
            coordinate_space=coordinate_space,
            constraints=constraints,
            children=children,
        )


Viewport = ViewportEntity


# FFmpeg Adapter Compatibility
def FFmpegVideoAdapter_shim(width=None, height=None, **kwargs):
    return RealFFmpegVideoAdapter()


FFmpegVideoAdapter = FFmpegVideoAdapter_shim

# Restoration of missing capability functions
from src.core._02_capabilities._01_scripting._02_planning.plan_smart_timeline_from_world import (
    plan_smart_timeline,
)

create_smart_timeline = plan_smart_timeline

# Placeholder placeholders removed (passive data violation)
from src.core._02_capabilities._01_scripting._01_analysis.get_orientation import (
    get_orientation,
)
from src.core._02_capabilities._01_scripting._01_analysis.layer_analyzer import (
    analyze_layer,
)
from src.core._02_capabilities._01_scripting._01_analysis.layer_classifier import (
    classify_layer,
)
from src.core._02_capabilities._01_scripting._01_analysis.layers_analyzer import (
    analyze_layers,
)
from src.core._02_capabilities._01_scripting._02_planning import (
    get_alternating_action_type,
    sort_layers_by_z_index,
)
from src.core._02_capabilities._01_scripting._02_planning.create_timeline import (
    create_timeline,
)
from src.core._02_capabilities._01_scripting._02_planning.estimate_duration import (
    estimate_duration,
)
from src.core._02_capabilities._01_scripting._02_planning.get_duration_for_action import (
    get_duration_for_action as calculate_duration,
)
from src.core._02_capabilities._01_scripting._03_generation.generate_and_save_manifest import (
    generate_and_save_manifest,
)
from src.core._02_capabilities._01_scripting._03_generation.generate_manifest import (
    generate_manifest,
)
from src.core._02_capabilities._01_scripting._03_generation.save_manifest import (
    save_manifest,
)
from src.core._02_capabilities._01_scripting._03_generation.script_generator_module import (
    generate_python_script,
)
from src.core._02_capabilities._02_animator._02_motion.generate_brush_path import (
    generate_brush_path,
)
from src.core._02_capabilities._02_animator._03_generators.create_brush_tool_for_layer import (
    create_brush_tool_for_layer,
)
from src.core._02_capabilities._02_animator._03_generators.generate_reveal_mask import (
    generate_reveal_mask,
)


def create_animator(width=800, height=600, world_id=None, **kwargs):
    if world_id is None:
        world_id = WorldId("LegacyWorld")
    return RealAnimatorEntity(world_id=world_id, **kwargs)


# Constants
MAGIC_5 = 5

import src.core._02_capabilities._01_scripting.scripting_protocol as scripting_protocol
import src.core._02_capabilities._02_animator.animator_protocol as animator_protocol
import src.core._02_capabilities._03_compositor.compositor_protocol as compositor_protocol
import src.core._02_capabilities._04_rendering.rendering_protocol as rendering_protocol
import src.core._02_capabilities._05_system.system_protocol as system_protocol
from src.core._01_taxonomy._01_value_objects._00_primitives.action_types import (
    ActionTrigger,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.actor_state import (
    ActorState,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.file_path import FilePath
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import Point2D
from src.core._01_taxonomy._01_value_objects._01_geometry.alignment import Alignment
from src.core._01_taxonomy._01_value_objects._01_geometry.z_index_value import (
    ZIndex as LayerZIndex,
)
from src.core._01_taxonomy._01_value_objects._02_visual.blend_mode import blend_to_dict
from src.core._01_taxonomy._01_value_objects._02_visual.mask import Mask
from src.core._01_taxonomy._01_value_objects._02_visual.opacity_value import Opacity
from src.core._01_taxonomy._01_value_objects._02_visual.orientation import Orientation
from src.core._01_taxonomy._01_value_objects._03_spatial.compositor_value import (
    CompositeFrame,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    SpatialDimension,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.keyframe import Keyframe
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_motion_path import (
    MotionPath,
)
from src.core._01_taxonomy._01_value_objects._05_psd.integrity_constraints import (
    PsdIntegrityConstraints,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.design_narrative import (
    DesignNarrative,
)
from src.core._01_taxonomy._01_value_objects._09_animation.action_type_value import (
    RevealStyle,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timing_constants import (
    BRUSH_DURATION,
)
from src.core._01_taxonomy._01_value_objects._10_config.engine_state import EngineState
from src.core._01_taxonomy._01_value_objects._12_compositor.compositor_dependencies import (
    CompositorDependencies,
)
from src.core._01_taxonomy._02_entities._03_layer._base import LayerEntityBase
from src.core._01_taxonomy._02_entities._03_layer._base import (
    Transform as LayerTransform,
)
from src.core._01_taxonomy._02_entities._04_camera._base import CameraEntityBase
from src.core._01_taxonomy._02_entities._05_brush.__init__ import CursorEntity
from src.core._01_taxonomy._02_entities._05_brush._animation_concern import (
    AnimationConcern,
)
from src.core._01_taxonomy._02_entities._06_animator.__init__ import AnimatorEntity
from src.core._01_taxonomy._02_entities._06_animator._cache_concern import CacheConcern
from src.core._01_taxonomy._02_entities._06_animator.virtual_actor_value import (
    BaseVirtualActor,
)
from src.core._01_taxonomy._03_aggregates._00_world._00_World_Base import (
    WorldEntityBase,
)
from src.core._01_taxonomy._04_events._01_lifecycle.lifecycle_events import (
    LifecycleEvent,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositing_backend import (
    CompositingBackend,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.exr_export_port import (
    ExrExportPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.primary.frame_output_port import (
    FrameData,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import NullLogger
from src.core._01_taxonomy._05_contracts._02_agents.agent_asset_manager import (
    AssetManager,
    AssetMetadata,
)
from src.core._01_taxonomy._05_contracts._03_protocols.animator_protocol import (
    AnimatorProtocol,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_FailSafe import PolicyFailSafe
from src.core._01_taxonomy._07_dtos._01_psd.layer import PsdLayerDTO
from src.core._01_taxonomy._07_dtos._02_render.config import CodecConfig
from src.core._02_capabilities._01_scripting._01_analysis.resolve_legacy_narrative_mode import (
    resolve_legacy_narrative_mode,
)
from src.core._02_capabilities._01_scripting._02_planning.create_narrative import (
    create_narrative,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    ScriptingProtocol,
    SimulationMode,
)
from src.core._02_capabilities._03_compositor._09_compose.create_frame_compositor import (
    create_frame_compositor,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositorProtocol,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    OutputSpec,
    PipelineStatistics,
    RenderingProtocol,
)
from src.core._02_capabilities._05_system.system_protocol import SystemProtocol
from src.infrastructure._01_platform._03_integrity.Adapter_SystemMonitor import (
    PsutilSystemMonitor,
)
from src.infrastructure._01_platform._03_integrity.Adapter_Time_System import (
    SystemTimeAdapter,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Composition import (
    PillowCompositionAdapter,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Image import (
    Adapter_Pillow_Image,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Modeler import (
    AdapterPillowModeler,
)
from src.infrastructure._03_external._02_compositor.Concern_Pillow_Constants import (
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)
from src.infrastructure._03_external._03_storage.Adapter_PsdTools import (
    BLEND_MODE_MAP,
    AdapterPsdTools,
)
from src.infrastructure._03_external._07_libraries.psd_tools_adapter import (
    PsdToolsAdapter,
)

# Aliases
RendererPort = GpuRendererPort  # Alias as a fallback
Vector2D = Vector2
PsdInputPort = PsdPort

__all__ = [
    "Action",
    "ActionHint",
    "AssetMetadata",
    "AssetType",
    "CameraAction",
    "CameraEntity",
    "LayerEntity",
    "SceneEntity",
    "SmartAction",
    "TimelineEntity",
    "TimelineAggregate",
    "Timeline",
    "ViewportEntity",
    "WorldEntity",
    "PersistentIdentity",
    "BaseEntity",
    "ZIndex",
    "Rect",
    "LayerId",
    "LayerType",
    "AnimatorAgent",
    # OUTPUT SERVICES
    "MediaOutputService",
    "ProjectManifest",
    "MediaOutputConfig",
    "MediaOutputPath",
    "ScriptingAgent",
    "CompositorAgent",
    "RenderingAgent",
    "SystemAgent",
    "CoordinateMapper",
    "RenderState",
    "Transform",
    "Vector2D",
    "create_animator",
    "AnimationPlan",
    "create_auto_fit_mapper",
    "create_coordinate_mapper",
    "create_for_world",
    "CompositorDependencies",
    "create_brush_tool_for_layer",
    "generate_reveal_mask",
    "generate_brush_path",
    "PsdInputPort",
    "ResultBox",
    "FrameCompositor",
    "PipelineManager",
    "LayerRenderPipeline",
    "LayerAnimationService",
    "ProducerEngine",
    "DirectorEngine",
    "create_smart_timeline",
    "create_timeline",
    "estimate_duration",
    "generate_and_save_manifest",
    "generate_manifest",
    "generate_python_script",
    "get_alternating_action_type",
    "plan_smart_timeline",
    "save_manifest",
    "sort_layers_by_z_index",
    "analyze_layer",
    "analyze_layers",
    "calculate_duration",
    "classify_layer",
    "get_orientation",
    "PsdPort",
    "VideoPort",
    "RendererPort",
    "CompositorPort",
    "GpuRendererPort",
    "AssetProviderPort",
    "FileSystemPort",
    "LoggerPort",
    "NotificationPort",
    "RandomPort",
    "TimePort",
    "RenderConfig",
    "ProducerConfig",
    "SequencingStrategy",
    "LayerManifest",
    "CompositorManifest",
    "LayerRenderConfig",
    "Resolution",
    "FrameRate",
    "Duration",
    "EngineProgress",
    "ActionType",
    "BlendMode",
    "Color",
    "EasingCurve",
    "EasingType",
    "Vector2",
    "Viewport",
    "FFmpegVideoAdapter",
    "execute_cpu_render",
    "execute_gpu_render",
    "CpuBackendAdapter",
    "ZLayer",
    "MAGIC_5",
    "PsdLayerDTO",
    "Opacity",
    "AnimatorEntity",
    "EngineState",
    "AnimatorProtocol",
    "CompositorProtocol",
    "RenderingProtocol",
    "ScriptingProtocol",
    "SystemProtocol",
    "Keyframe",
    "MotionPath",
    "Point2D",
    "RevealStyle",
    "CacheConcern",
    "BaseVirtualActor",
    "CameraEntityBase",
    "blend_to_dict",
    "CompositeFrame",
    "Alignment",
    "CursorEntity",
    "AnimationConcern",
    "LayerEntityBase",
    "LayerTransform",
    "Mask",
    "ImageProcessingPort",
    "CodecConfig",
    "CompositingBackend",
    "ExrExportPort",
    "NullLogger",
    "DesignNarrative",
    "BRUSH_DURATION",
    "ScriptingAgent",
    "SimulationMode",
    "resolve_legacy_narrative_mode",
    "create_narrative",
    "TimelineAction",
    "OutputSpec",
    "PipelineStatistics",
    "FilePath",
    "FrameData",
    "LayerZIndex",
    "Orientation",
    "PsutilSystemMonitor",
    "SystemTimeAdapter",
    "PillowCompositionAdapter",
    "Adapter_Pillow_Image",
    "AdapterPillowModeler",
    "VIDEO_HEIGHT",
    "VIDEO_WIDTH",
    "AdapterPsdTools",
    "BLEND_MODE_MAP",
    "PsdToolsAdapter",
    "create_frame_compositor",
    "ActionTrigger",
    "PsdIntegrityConstraints",
    "WorldEntityBase",
    "LifecycleEvent",
    "PolicyFailSafe",
    "ActorState",
    "AssetManager",
    "SpatialDimension",
    "animator_protocol",
    "compositor_protocol",
    "rendering_protocol",
    "scripting_protocol",
    "system_protocol",
    "LayerAnalysis",
    "animate_brush",
    "animate_drag",
    "OverlayMode",
    "AdapterPillowUI",
    "AnimatorStateHelper",
]
