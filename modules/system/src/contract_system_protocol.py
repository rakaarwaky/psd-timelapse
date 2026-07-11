"""
Module: _05_system/system_protocol.py

Tujuan:
    Contract Definition untuk System: Layanan pendukung inti, IO, integritas, dan orkestrasi internal (System).

Masalah:
    Dibutuhkan pemisahan antara definisi interface dan implementasi logic.

Solusi:
    Mendefinisikan protokol (interface) yang harus dipatuhi oleh layanan dalam sub-modul System.
"""

from __future__ import annotations

import src.core._01_taxonomy._02_entities._02_asset.entity as _asset_entity_stub  # noqa: F401 (empty stub, coverage)
import src.core._01_taxonomy._05_contracts._04_specs.renderable as _renderable_stub  # noqa: F401 (empty stub, coverage)
import src.core._01_taxonomy._07_dtos._01_psd.validation as _validation_stub  # noqa: F401 (empty stub, coverage)
from src.core._01_taxonomy._01_value_objects._00_primitives.action_result import (
    ActionResult,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.action_types import (
    ActionPriority,
    ActionTrigger,
    ActionType,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.actor_state import (
    ActorState,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.asset_state import (
    AssetState,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.base import (
    _BaseFloatValue as BaseFloatValue,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.base import (
    _BaseIntValue as BaseIntValue,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.base import (
    _BaseStringValue as BaseStringValue,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.byte_size import (
    ByteSize,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.causality import (
    TemporalEnforcerState,
    TemporalEvent,
    TemporalViolationType,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.direction import (
    Direction,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.drag_state import (
    DragState,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.file_path import (
    FilePath,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.geometry import (
    BaseCoordinateSpace,
    BaseScale,
    BaseZIndex,
    CompositionOrder,
    Rect,
    Vector2,
    ZIndex,
    ZLayer,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    ID,
    AbstractId,
    AssetId,
    LayerId,
    TimelineId,
    Uuid,
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identity import (
    IdentityRegistry,
    PersistentIdentity,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identity_status import (
    IdentityRelationshipType,
    IdentityStatus,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.mechanics import (
    PsychologicalTiming,
    TemperamentProfile,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.normalized_float import (
    NormalizedFloat,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.path_type import (
    PathType,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.psd import (
    LayerKind,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.psd import (
    LayerKind as PsdLayerKind,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.range import (
    ValueRange,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
    ValidationReport,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    E,
    Err,
    Ok,
    ResultBox,
    Validation,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.timestamp import (
    Timestamp,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.visual import (
    BaseBlendMode,
    BaseColor,
    BaseOpacity,
    BaseResolution,
    VisualPassType,
)
from src.core._01_taxonomy._01_value_objects._01_geometry import (
    Alignment,
    Angle,
    LayoutDirection,
    PixelDimension,
    Rect2D,
    Scale2D,
    Size,
    Speed,
    Transform2D,
    Vector2D,
    rect,
)
from src.core._01_taxonomy._01_value_objects._02_visual import (
    BlendMode,
    Color,
    Opacity,
    Resolution,
)
from src.core._01_taxonomy._01_value_objects._02_visual.resolution_value import (
    MAGIC_5,
)
from src.core._01_taxonomy._01_value_objects._02_visual.reveal_mask import RevealMask
from src.core._01_taxonomy._01_value_objects._02_visual.static_overlay import (
    HUDOverlay,
    StaticHUDManager,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.compositor_value import (
    CompositeLayerKind,
    LayerType,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.dpi import (
    DotsPerInch,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    Viewport as ViewportEntity,
)
from src.core._01_taxonomy._01_value_objects._04_temporal import (
    Duration,
    FrameRate,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.keyframe import (
    KeyframeType,
)
from src.core._01_taxonomy._01_value_objects._05_psd.asset_type import (
    AssetType,
)
from src.core._01_taxonomy._01_value_objects._05_psd.integrity_constraints import (
    PsdIntegrityConstraints,
    SpecPsdIntegrity,
)
from src.core._01_taxonomy._01_value_objects._05_psd.psd_file import (
    PsdFile,
)
from src.core._01_taxonomy._01_value_objects._05_psd.psd_mandate import (
    BasePSDMandate,
    PsdMandate,
)
from src.core._01_taxonomy._01_value_objects._05_psd.psd_validation_result import (
    PsdComplianceLevel,
    PsdValidationResult,
    RoleValidationResult,
)
from src.core._01_taxonomy._01_value_objects._05_psd.renderable_requirements import (
    CameraType,
    RenderableRequirements,
    SpecRenderable,
    TimelineCapability,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.layer_classification import (
    LayerClassification,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.narrative_perspective import (
    NarrativePerspective,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.revelation_type import (
    NarrativeRevelation as RevelationType,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.simulation_mode import (
    SimulationMode,
)
from src.core._01_taxonomy._01_value_objects._07_manifest import (
    LayerManifest,
    RenderManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.compositor_manifest_value import (
    CompositorManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.project_manifest import (
    ManifestLayer,
    ProjectManifest,
    ProjectStatus,
)
from src.core._01_taxonomy._01_value_objects._10_config import (
    AnimatorConfig,
    EngineState,
    MediaOutputConfig,
    ProducerConfig,
    RenderConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.compositor_config import (
    CompositorConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.director_profile import (
    DirectorProfile,
    DirectorStyle,
)
from src.core._01_taxonomy._01_value_objects._10_config.engine_state import (
    EngineProgress,
)
from src.core._01_taxonomy._01_value_objects._10_config.layer_render_config_value import (
    LayerRenderConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.layout_config_value import (
    LayoutConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.media_output_path import (
    FINAL_VIDEO_FILENAME,
    FRAME_PATTERN,
    MANIFEST_FILENAME,
    PREVIEW_FILENAME,
    MediaOutputPath,
)
from src.core._01_taxonomy._01_value_objects._10_config.memory_limit_value import (
    MemoryLimit,
)
from src.core._01_taxonomy._01_value_objects._10_config.output_config import (
    ColorSpaceType,
    CompressionType,
    FormatType,
    OutputConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.pipeline_config import (
    PipelineConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.pipeline_config_value import (
    RenderMode,
)
from src.core._01_taxonomy._01_value_objects._10_config.pipeline_state import (
    PipelineProgress,
    PipelineState,
    ProgressCallback,
)
from src.core._01_taxonomy._01_value_objects._10_config.pipeline_step_value import (
    PipelineStep,
)
from src.core._01_taxonomy._01_value_objects._10_config.viewport_config import (
    ViewportConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.worker_count_value import (
    WorkerCount,
)
from src.core._01_taxonomy._01_value_objects._11_statistics.io_latency import (
    IOLatency,
)
from src.core._01_taxonomy._01_value_objects._11_statistics.pipeline_statistics import (
    PipelineStatistics,
)
from src.core._01_taxonomy._01_value_objects._11_statistics.render_throughput import (
    RenderThroughput,
)
from src.core._01_taxonomy._01_value_objects._11_statistics.resource_usage_snapshot import (
    ResourceUsageSnapshot,
)
from src.core._01_taxonomy._01_value_objects._13_system.concern_data import (
    ConcernResult,
    Severity,
)
from src.core._01_taxonomy._01_value_objects._13_system.config_resolver import (
    SystemConfigResolver,
)
from src.core._01_taxonomy._01_value_objects._13_system.event_data import (
    DispatchedEvent,
    EventDispatcherConfig,
    EventLevel,
)
from src.core._01_taxonomy._01_value_objects._13_system.event_publisher_defaults import (
    EVENT_HISTORY_MAX,
)
from src.core._01_taxonomy._01_value_objects._13_system.job_data import (
    JobState,
    RenderJob,
)
from src.core._01_taxonomy._01_value_objects._13_system.loader_data import (
    LoadedDocument,
    LoadedLayer,
)
from src.core._01_taxonomy._01_value_objects._13_system.media_output_constants import (
    PROJECT_ID_DIGITS,
    PROJECT_ID_PARTS_MIN,
)
from src.core._01_taxonomy._01_value_objects._13_system.orchestrator_data import (
    SystemState,
)
from src.core._01_taxonomy._01_value_objects._13_system.port_definitions import (
    PortDefinition,
)
from src.core._01_taxonomy._01_value_objects._13_system.port_registry_constants import (
    PORT_TYPE_REGISTRY,
)
from src.core._01_taxonomy._01_value_objects._13_system.registry_data import (
    PortStatus,
    RegistryReport,
)
from src.core._01_taxonomy._01_value_objects._13_system.render_job_transitions import (
    JOB_STATE_TRANSITIONS,
)
from src.core._01_taxonomy._01_value_objects._13_system.system_constants import (
    DEFAULT_BASE_PATH,
    DEFAULT_STORAGE_PATH,
    MANIFEST_KEYWORD,
    REQUIRED_EXPORT,
    SYSTEM_MODULE_NAME,
)
from src.core._01_taxonomy._01_value_objects._13_system.validation_data import (
    SystemValidationReport,
)
from src.core._01_taxonomy._01_value_objects._13_system.validation_data import (
    ValidationResult as SystemValidationResult_VO,
)
from src.core._01_taxonomy._02_entities._02_asset.entity import AssetEntity
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity
from src.core._01_taxonomy._02_entities._04_camera import CameraEntity
from src.core._01_taxonomy._02_entities._05_brush import (
    BrushCursorEntity,
    DragCursorEntity,
)
from src.core._01_taxonomy._02_entities._05_brush.drag_entity import (
    DragCursorEntityBase,
)
from src.core._01_taxonomy._02_entities._05_brush.reveal_mask import (
    MaskData,
)
from src.core._01_taxonomy._02_entities._05_brush.reveal_mask_entity import (
    RevealMaskEntity,
)
from src.core._01_taxonomy._02_entities._06_animator import AnimatorEntity
from src.core._01_taxonomy._02_entities._07_render import RenderConfigEntity
from src.core._01_taxonomy._02_entities.base import BaseEntity
from src.core._01_taxonomy._03_aggregates._00_world._00_World_Base import (
    WorldEntityBase,
)
from src.core._01_taxonomy._03_aggregates._00_world._01_World_Aggregate import (
    WorldAggregate,
)
from src.core._01_taxonomy._03_aggregates._00_world._02_Integrity_Concern import (
    IntegrityConcern,
)
from src.core._01_taxonomy._03_aggregates._00_world._03_Structure_Concern import (
    StructureConcern,
)
from src.core._01_taxonomy._03_aggregates._00_world._04_Bridge_Concern import (
    BridgeConcern,
)
from src.core._01_taxonomy._03_aggregates._01_document._geometry_concern import (
    GeometryConcern,
)
from src.core._01_taxonomy._03_aggregates._01_document.aggregate import (
    DocumentEntity,
)
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate,
)
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate as TimelineEntity,
)
from src.core._01_taxonomy._03_aggregates._03_scene.aggregate import (
    SceneAggregate,
)
from src.core._01_taxonomy._03_aggregates.base import (
    BaseAggregate,
)
from src.core._01_taxonomy._04_events._00_types.payload_structure import (
    Event,
    EventType,
)
from src.core._01_taxonomy._04_events._01_lifecycle.lifecycle_events import (
    LifecycleEvent,
)
from src.core._01_taxonomy._04_events._02_health.health_events import (
    HealthEvent,
)
from src.core._01_taxonomy._04_events._03_progress.progress_events import (
    ProgressEvent,
)
from src.core._01_taxonomy._04_events._04_decision.decision_events import (
    DecisionEvent,
)
from src.core._01_taxonomy._04_events._05_render.render_events import (
    RenderEvent,
    RenderJobCompletedEvent,
    RenderJobFailedEvent,
    RenderProgressEvent,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.camera_like import (
    CameraLike,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.cursor_overlay_port import (
    CursorOverlayPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.layer_compositor_port import (
    LayerCompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.viewport_like import (
    ViewportLike,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.asset_loader_port import (
    AssetLoaderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdLayerInfo,
    PsdReaderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import (
    VideoPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.primary.psd_input_port import (
    PsdInputPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.secondary.Port_Monitoring import (
    LogLevel,
    MonitoringPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.asset_provider_port import (
    AssetProviderPort,
    FontLike,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.cache_port import (
    CachePort,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.file_system_port import (
    FileSystemPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.domain_event import (
    DomainEvent,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.logger_port import (
    LoggerPort,
    NullLogger,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import (
    EventCallback,
    EventName,
    EventPayload,
    NotificationPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.random_port import (
    RandomPort,
    T,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.system_monitor_port import (
    SystemMonitorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import (
    TimePort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.visual_debug_port import (
    ImageLike,
    VisualDebuggerPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.system.worker_port import (
    WorkerPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.ui.ui_renderer_port import (
    UIRendererPort,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_asset_manager import (
    AssetContext,
    AssetManager,
    AssetMetadata,
    AssetValidationResult,
    ValidationIssue,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_identity_manager import (
    IdentityManager,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_scripting import (
    ScriptingAgent,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_system_governor import (
    SystemGovernor,
)
from src.core._01_taxonomy._05_contracts._03_adapters.adapter_registry import (
    ExternalAdapters,
)
from src.core._01_taxonomy._05_contracts._03_adapters.image_processing_adapter_protocol import (
    ImageProcessingAdapterProtocol,
)
from src.core._01_taxonomy._05_contracts._03_adapters.io_adapter_protocol import (
    IOAdapterProtocol,
)
from src.core._01_taxonomy._05_contracts._03_adapters.media_adapter_protocol import (
    MediaAdapterProtocol,
)
from src.core._01_taxonomy._05_contracts._03_adapters.telemetry_adapter_protocol import (
    TelemetryAdapterProtocol,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_FailSafe import (
    PolicyFailSafe,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_GuardBatchMemoryCycle import (
    GuardBatchMemoryCycle,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_GuardIntegrity import (
    GuardIntegrity,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_GuardMemory import (
    GuardMemory,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_GuardResourceBoundedness import (
    GuardResourceBoundedness,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_ResourceCap import (
    PolicyResourceCap,
)
from src.core._01_taxonomy._06_contexts.Context_Execution import (
    ContextExecution,
)
from src.core._01_taxonomy._07_dtos import (
    JobStatus,
    MetricType,
    RenderProgressDTO,
    RenderRequestDTO,
    SystemMetrics,
    TelemetryBatchDTO,
    TelemetryMetric,
)
from modules.shared.src.scripting.taxonomy_scripting_layer_vo import (
    PsdLayerDataVO as PsdLayerDTO,
)
from src.core._01_taxonomy._08_policies.Policy_CleanupRetention import (
    CleanupPolicy,
    PolicyCleanupRetention,
)
from src.core._01_taxonomy._08_policies.Policy_RetryFallback import (
    PolicyRetryFallback,
    RetryPolicy,
)
from src.core._02_capabilities._05_system.null_notifier import NullNotifier

try:
    from src.core._01_taxonomy._08_policies.Policy_ResourceBudget import (
        PolicyResourceBudget,
        ResourceAvailability,
        ResourceBudgetPolicy,
        ResourceRequirement,
        ResourceType,
    )
except Exception:  # pragma: no cover
    PolicyResourceBudget = object
    ResourceAvailability = dict
    ResourceBudgetPolicy = object
    ResourceRequirement = dict
    ResourceType = str
from src.core._01_taxonomy._01_value_objects._00_primitives.action_types import (
    describe_action_types,
)
from src.core._01_taxonomy._01_value_objects._05_psd.psd_header_reader import (
    read_psd_header,
    validate_dimensions,
)
from src.core._01_taxonomy._01_value_objects._13_system.port_definitions import (
    get_system_port_definitions,
)
from src.core._02_capabilities._05_system._07_logic.policy_time_limit import (
    TimeLimitPolicy,
    TimeoutException,
)

TAXONOMY_STATUS = {
    "AssetLoaderPort": "RESERVED",
    "AssetProviderPort": "RESERVED",
    "CachePort": "RESERVED",
    "CameraLike": "RESERVED",
    "CompositorPort": "RESERVED",
    "CursorOverlayPort": "RESERVED",
    "LayerCompositorPort": "RESERVED",
    "PsdInputPort": "RESERVED",
    "PsdReaderPort": "RESERVED",
    "SystemMonitorPort": "RESERVED",
    "TimePort": "ACTIVE",
    "UIRendererPort": "RESERVED",
    "VideoPort": "RESERVED",
    "ViewportLike": "RESERVED",
    "VisualDebuggerPort": "RESERVED",
    "NotificationPort": "ACTIVE",
    "RandomPort": "ACTIVE",
    "WorkerPort": "ACTIVE",
    "BaseCoordinateSpace": "RESERVED",
    "BaseScale": "RESERVED",
    "BaseZIndex": "RESERVED",
    "CompositionOrder": "RESERVED",
    "Rect": "RESERVED",
    "rect": "RESERVED",
    "ZIndex": "RESERVED",
    "ZLayer": "RESERVED",
    "BaseBlendMode": "RESERVED",
    "BaseColor": "RESERVED",
    "BaseOpacity": "RESERVED",
    "BaseResolution": "RESERVED",
    "DragState": "RESERVED",
    "ByteSize": "RESERVED",
    "PathType": "RESERVED",
    "NormalizedFloat": "RESERVED",
    "PersistentIdentity": "RESERVED",
    "IdentityRegistry": "RESERVED",
    "IdentityRelationshipType": "RESERVED",
    "IdentityStatus": "RESERVED",
    "ActionPriority": "RESERVED",
    "ActionTrigger": "RESERVED",
    "ActionType": "RESERVED",
    "describe_action_types": "RESERVED",
    "TemporalEnforcerState": "RESERVED",
    "TemporalEvent": "RESERVED",
    "TemporalViolationType": "RESERVED",
    "BaseFloatValue": "RESERVED",
    "BaseIntValue": "RESERVED",
    "BaseStringValue": "RESERVED",
    "VisualPassType": "RESERVED",
    "RevealMask": "RESERVED",
    "MAGIC_5": "RESERVED",
    "CompositeLayerKind": "RESERVED",
    "IOLatency": "RESERVED",
    "RenderThroughput": "RESERVED",
    "ResourceUsageSnapshot": "RESERVED",
    "SystemConfigResolver": "RESERVED",
    "PROJECT_ID_DIGITS": "RESERVED",
    "PROJECT_ID_PARTS_MIN": "RESERVED",
    "ImageProcessingAdapterProtocol": "RESERVED",
    "IOAdapterProtocol": "RESERVED",
    "MediaAdapterProtocol": "RESERVED",
    "TelemetryAdapterProtocol": "RESERVED",
    "RetryPolicy": "RESERVED",
    "PolicyCleanupRetention": "RESERVED",
    "PolicyResourceBudget": "RESERVED",
    "PolicyRetryFallback": "RESERVED",
    "NarrativeRevelation": "RESERVED",
    "EVENT_HISTORY_MAX": "RESERVED",
    "JobState": "RESERVED",
    "RenderJob": "RESERVED",
    "LoadedLayer": "RESERVED",
    "LoadedDocument": "RESERVED",
    "SystemState": "RESERVED",
    "DispatchedEvent": "RESERVED",
    "EventDispatcherConfig": "RESERVED",
    "EventLevel": "RESERVED",
    "Severity": "RESERVED",
    "ConcernResult": "RESERVED",
    "SystemValidationReport": "RESERVED",
    "SystemValidationResult_VO": "RESERVED",
    "PortStatus": "RESERVED",
    "RegistryReport": "RESERVED",
}

TAXONOMY_STATUS_REASON = {
    "AssetLoaderPort": "Required for future external asset resolution.",
    "AssetProviderPort": "Required for future internal asset caching.",
    "CachePort": "Required for future memory caching optimizations.",
    "CameraLike": "Future unified interface for camera-like entities.",
    "CompositorPort": "Future base compositor communication port.",
    "CursorOverlayPort": "Future custom UI cursor rendering.",
    "LayerCompositorPort": "Future layer-specific compositing strategy.",
    "PsdInputPort": "Reservasi port input PSD untuk skenario ingestion lintas adaptor.",
    "PsdReaderPort": "Reservasi port pembaca PSD lintas provider eksternal.",
    "SystemMonitorPort": "Reservasi monitoring sistem untuk telemetry runtime lanjutan.",
    "TimePort": "Implementasi konkret tersedia via SystemTimePort + get_time_port() dan terpasang pada wire SystemAgent.",
    "UIRendererPort": "Reservasi rendering UI overlay lintas surface.",
    "VideoPort": "Reservasi port video agar kontrak media tetap stabil.",
    "ViewportLike": "Reservasi alias viewport-like untuk kompatibilitas mapper.",
    "VisualDebuggerPort": "Reservasi debugger visual untuk observability lanjutan.",
    "NotificationPort": "Event-driven notification system implemented and actively used for progress, errors, and warnings across all capabilities.",
    "RandomPort": "Deterministic random generation implemented for reproducible animations.",
    "WorkerPort": "Thread pool implemented for background task execution across capabilities.",
    "BaseCoordinateSpace": "Base class for coordinate space implementations.",
    "BaseScale": "Base class for scale value objects.",
    "BaseZIndex": "Base class for Z-index value objects.",
    "CompositionOrder": "Required for future composition order tracking.",
    "Rect": "Required for future rectangle operations.",
    "ZIndex": "Required for future Z-index calculations.",
    "ZLayer": "Required for future Z-layer management.",
    "BaseBlendMode": "Base class for blend mode implementations.",
    "BaseColor": "Base class for color implementations.",
    "BaseOpacity": "Base class for opacity implementations.",
    "BaseResolution": "Base class for resolution implementations.",
    "DragState": "Required for future drag state tracking.",
    "ByteSize": "Required for future byte size calculations.",
    "PathType": "Required for future path type discrimination.",
    "NormalizedFloat": "Required for future normalized float operations.",
    "PersistentIdentity": "Required for future persistent identity tracking.",
    "IdentityRegistry": "Required for future identity registry operations.",
    "IdentityRelationshipType": "Required for future identity relationship types.",
    "IdentityStatus": "Required for future identity status tracking.",
    "ActionPriority": "Required for future action priority definitions.",
    "ActionTrigger": "Required for future action trigger types.",
    "ActionType": "Required for future action type discrimination.",
    "describe_action_types": "Required for future action type introspection.",
    "TemporalEnforcerState": "Required for future temporal causality checks.",
    "TemporalEvent": "Required for future temporal event tracking.",
    "TemporalViolationType": "Required for future temporal violation types.",
    "BaseFloatValue": "Base class for float value objects.",
    "BaseIntValue": "Base class for int value objects.",
    "BaseStringValue": "Base class for string value objects.",
    "VisualPassType": "Required for future visual pass type discrimination.",
    "RevealMask": "Required for future reveal mask operations.",
    "MAGIC_5": "Internal constant for digit validation.",
    "CompositeLayerKind": "Required for future composite layer type discrimination.",
    "IOLatency": "Required for future IO latency tracking.",
    "RenderThroughput": "Required for future render throughput metrics.",
    "ResourceUsageSnapshot": "Required for future resource usage snapshots.",
    "SystemConfigResolver": "Required for future system configuration resolution.",
    "PROJECT_ID_DIGITS": "Internal constant for project ID format.",
    "PROJECT_ID_PARTS_MIN": "Internal constant for project ID validation.",
    "ImageProcessingAdapterProtocol": "Required for future image processing adapters.",
    "IOAdapterProtocol": "Required for future IO adapters.",
    "MediaAdapterProtocol": "Required for future media adapters.",
    "TelemetryAdapterProtocol": "Required for future telemetry adapters.",
    "RetryPolicy": "Required for future retry policy configurations.",
    "PolicyCleanupRetention": "Required for future cleanup retention policies.",
    "PolicyResourceBudget": "Required for future resource budget policies.",
    "PolicyRetryFallback": "Required for future retry fallback policies.",
    "NarrativeRevelation": "Required for future narrative revelation types.",
    "EVENT_HISTORY_MAX": "Internal constant for event history limits.",
    "JobState": "Required for future job state tracking.",
    "RenderJob": "Required for future render job definitions.",
    "LoadedLayer": "Required for future loaded layer tracking.",
    "LoadedDocument": "Required for future loaded document tracking.",
    "SystemState": "Required for future system state snapshots.",
    "DispatchedEvent": "Required for future dispatched event tracking.",
    "EventDispatcherConfig": "Required for future event dispatcher configuration.",
    "EventLevel": "Required for future event level discrimination.",
    "Severity": "Required for future severity level tracking.",
    "ConcernResult": "Required for future concern result operations.",
    "SystemValidationReport": "Required for future system validation reporting.",
    "SystemValidationResult_VO": "Required for future system validation results.",
    "PortStatus": "Required for future port status tracking.",
    "RegistryReport": "Required for future registry reporting.",
}

SystemConfig = RenderConfig
# Geometry Aliases
Viewport = ViewportEntity
WorldEntity = WorldAggregate


def to_dto(value):
    """Normalize report/object menjadi DTO dict untuk boundary IO/API."""
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return value.to_dict()
    if isinstance(value, dict):
        return value
    return {"value": value}


def from_dto(data, dto_type):
    """Bangun object taxonomy dari DTO dict jika factory `from_dict` tersedia."""
    if isinstance(data, dict) and hasattr(dto_type, "from_dict"):
        return dto_type.from_dict(data)
    return data


def to_dto_list(values):
    """Konversi list object menjadi list DTO dict."""
    return [to_dto(item) for item in values]


def layer_to_dto(layer):
    """Alias DTO serializer untuk layer-like entity."""
    return to_dto(layer)


# === Auto-added: Missing taxonomy imports for protocol enforcement ===

from types import SimpleNamespace

from src.core._01_taxonomy._05_contracts._02_agents.agent_system_governor import (
    SystemGovernor as SystemProtocolContract,
)


def SystemProtocol(*args, **kwargs):
    """Classless compatibility factory for protocol namespace."""
    _obj = SimpleNamespace(_capability_name="SystemProtocol")
    _obj.contract = SystemProtocolContract
    return _obj


def LoaderConcern(*args, **kwargs):
    """Compatibility marker for loader-related concern checks (classless factory)."""
    return SimpleNamespace(_capability_name="LoaderConcern")


def MemoryConcern(*args, **kwargs):
    """Compatibility marker for memory-related concern checks (classless factory)."""
    return SimpleNamespace(_capability_name="MemoryConcern")


__all__ = [
    "ActionPriority",
    "ActionTrigger",
    "ActionType",
    "Alignment",
    "Angle",
    "AnimatorEntity",
    "AssetId",
    "AssetLoaderPort",
    "AssetManager",
    "AssetProviderPort",
    "AssetState",
    "AssetEntity",
    "AssetType",
    "BaseAggregate",
    "BaseBlendMode",
    "BaseColor",
    "BaseCoordinateSpace",
    "BaseEntity",
    "BaseOpacity",
    "BaseResolution",
    "BaseScale",
    "BaseZIndex",
    "BlendMode",
    "BrushCursorEntity",
    "ByteSize",
    "CachePort",
    "CameraEntity",
    "CameraLike",
    "CameraType",
    "Color",
    "ColorSpaceType",
    "CompositionOrder",
    "CompositorConfig",
    "CompositorPort",
    "CompositorManifest",
    "CompressionType",
    "ContextExecution",
    "DecisionEvent",
    "Direction",
    "DirectorProfile",
    "DirectorStyle",
    "DocumentEntity",
    "DomainEvent",
    "DotsPerInch",
    "DragCursorEntity",
    "DragCursorEntityBase",
    "DragState",
    "Duration",
    "E",
    "EngineProgress",
    "EngineState",
    "Err",
    "EVENT_HISTORY_MAX",
    "Event",
    "EventCallback",
    "EventName",
    "EventPayload",
    "EventType",
    "FINAL_VIDEO_FILENAME",
    "FRAME_PATTERN",
    "FilePath",
    "FileSystemPort",
    "FontLike",
    "FormatType",
    "FrameRate",
    "GeometryConcern",
    "LoaderConcern",
    "GuardBatchMemoryCycle",
    "GuardIntegrity",
    "GuardMemory",
    "GuardResourceBoundedness",
    "GpuRendererPort",
    "HealthEvent",
    "ID",
    "IdentityManager",
    "IdentityRegistry",
    "IdentityRelationshipType",
    "IdentityStatus",
    "ImageLike",
    "IntegrityConcern",
    "JOB_STATE_TRANSITIONS",
    "LayerClassification",
    "LayerEntity",
    "LayerId",
    "ExternalAdapters",
    "CleanupPolicy",
    "ResourceAvailability",
    "ResourceBudgetPolicy",
    "ResourceRequirement",
    "ResourceType",
    "ActionResult",
    "PortDefinition",
    "get_system_port_definitions",
    "LayerKind",
    "LayerManifest",
    "LayerRenderConfig",
    "ManifestLayer",
    "LayerType",
    "LayoutConfig",
    "LayoutDirection",
    "LifecycleEvent",
    "LogLevel",
    "LoggerPort",
    "MANIFEST_FILENAME",
    "MediaOutputConfig",
    "MediaOutputPath",
    "MemoryLimit",
    "MemoryConcern",
    "MetricType",
    "ModuleValidationReport",
    "MonitoringPort",
    "NarrativePerspective",
    "NormalizedFloat",
    "NotificationPort",
    "NullLogger",
    "NullNotifier",
    "Ok",
    "Opacity",
    "OutputConfig",
    "PORT_TYPE_REGISTRY",
    "PREVIEW_FILENAME",
    "PersistentIdentity",
    "PathType",
    "PipelineConfig",
    "PipelineProgress",
    "PipelineState",
    "PipelineStatistics",
    "PipelineStep",
    "VideoPort",
    "PixelDimension",
    "PolicyFailSafe",
    "PolicyResourceCap",
    "ProducerConfig",
    "ProgressCallback",
    "ProgressEvent",
    "ProjectManifest",
    "ProjectStatus",
    "PsdComplianceLevel",
    "PsdFile",
    "PsdInputPort",
    "PsdIntegrityConstraints",
    "PsdLayerDTO",
    "PsdLayerKind",
    "PsdLayerInfo",
    "PsdMandate",
    "PsdReaderPort",
    "PsdValidationResult",
    "PsychologicalTiming",
    "RandomPort",
    "Rect",
    "Rect2D",
    "RenderConfig",
    "RenderConfigEntity",
    "RenderEvent",
    "RenderJobCompletedEvent",
    "RenderJobFailedEvent",
    "RenderManifest",
    "RenderMode",
    "RenderProgressEvent",
    "RenderableRequirements",
    "Resolution",
    "ResultBox",
    "RevelationType",
    "RoleValidationResult",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "Scale2D",
    "SceneAggregate",
    "ScriptingAgent",
    "SimulationMode",
    "Size",
    "SpecPsdIntegrity",
    "SpecRenderable",
    "Speed",
    "StructureConcern",
    "SystemGovernor",
    "SystemMetrics",
    "SystemMonitorPort",
    "SystemConfig",
    "SystemProtocol",
    "T",
    "TelemetryBatchDTO",
    "TelemetryMetric",
    "TemperamentProfile",
    "TemporalEnforcerState",
    "TemporalEvent",
    "TemporalViolationType",
    "TimeLimitPolicy",
    "TimePort",
    "TimelineAggregate",
    "TimelineCapability",
    "TimelineId",
    "TimeoutException",
    "Timestamp",
    "Transform2D",
    "UIRendererPort",
    "Uuid",
    "Validation",
    "DEFAULT_BASE_PATH",
    "DEFAULT_STORAGE_PATH",
    "MANIFEST_KEYWORD",
    "REQUIRED_EXPORT",
    "SYSTEM_MODULE_NAME",
    "ValidationIssue",
    "ValueRange",
    "Vector2",
    "Vector2D",
    "Viewport",
    "ViewportConfig",
    "ViewportLike",
    "VisualDebuggerPort",
    "WorkerCount",
    "WorkerPort",
    "WorldAggregate",
    "WorldEntityBase",
    "WorldId",
    "ZIndex",
    "ZLayer",
    "describe_action_types",
    "read_psd_header",
    "rect",
    # Auto-resolved orphans
    "HUDOverlay",
    "KeyframeType",
    "MaskData",
    "RevealMaskEntity",
    "StaticHUDManager",
    "validate_dimensions",
    # Auto-resolved orphans
    "CursorOverlayPort",
    "LayerCompositorPort",
    "TimelineEntity",
    "ValidationReport",
    # System taxonomy VOs
    "SystemValidationResult_VO",
    "SystemValidationReport",
    "PortStatus",
    "RegistryReport",
    "Severity",
    "ConcernResult",
    "EventLevel",
    "DispatchedEvent",
    "EventDispatcherConfig",
    "JobState",
    "RenderJob",
    "LoadedLayer",
    "LoadedDocument",
    "SystemState",
    # Orphan resolution - additional taxonomy exports
    "BaseFloatValue",
    "BaseIntValue",
    "BaseStringValue",
    "VisualPassType",
    "RevealMask",
    "MAGIC_5",
    "CompositeLayerKind",
    "IOLatency",
    "RenderThroughput",
    "ResourceUsageSnapshot",
    "SystemConfigResolver",
    "PROJECT_ID_DIGITS",
    "PROJECT_ID_PARTS_MIN",
    "ImageProcessingAdapterProtocol",
    "IOAdapterProtocol",
    "MediaAdapterProtocol",
    "TelemetryAdapterProtocol",
    "RetryPolicy",
    "PolicyCleanupRetention",
    "PolicyResourceBudget",
    "PolicyRetryFallback",
    "JobStatus",
    "RenderProgressDTO",
    "RenderRequestDTO",
    "ResultBox",
    "Ok",
    "Err",
    # Runtime contract alignment
    "AbstractId",
    "ActorState",
    "AnimatorConfig",
    "AssetContext",
    "AssetMetadata",
    "AssetValidationResult",
    "BasePSDMandate",
    "BridgeConcern",
    "from_dto",
    "layer_to_dto",
    "to_dto",
    "to_dto_list",
    "ViewportEntity",
    "WorldEntity",
]
