"""
Purpose: Contract Definition untuk System: Layanan pendukung inti, IO, integritas, dan orkestrasi internal (System).
"""

from __future__ import annotations

from modules.shared.src.animator.taxonomy_animator_vo import ActionType
from modules.shared.src.common.taxonomy_base_vo import ActorState
from modules.system.src.capabilities_domain import AssetState
from modules.shared.src.common.taxonomy_common_vo import ByteSize
from modules.shared.src.animator.taxonomy_animator_temporal_vo import TemporalEnforcerState, TemporalEvent
from modules.shared.src.animator.taxonomy_animator_vo import TemporalViolationType
from modules.shared.src.animator.contract_animation_path_builder_protocol import Direction
from modules.shared.src.common.taxonomy_base_vo import DragState
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_base_vo import CompositionOrder, ZLayer
from modules.shared.src.animator.taxonomy_animator_domain_vo import Rect
from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.common.taxonomy_common_vo import LayerId, Uuid
from modules.shared.src.common.taxonomy_base_event import TimelineId
from modules.shared.src.animator.taxonomy_animator_domain_vo import WorldId
from modules.system.src.capabilities_domain import ID
from modules.shared.src.common.taxonomy_common_vo import PersistentIdentity
from modules.system.src.capabilities_rules import IdentityRegistry
from modules.shared.src.common.taxonomy_common_vo import IdentityStatus
from modules.shared.src.common.taxonomy_base_event import PathType
from modules.shared.src.common.taxonomy_common_vo import LayerKind
from modules.shared.src.common.taxonomy_common_vo import LayerKind as PsdLayerKind
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
)
from modules.system.src.capabilities_rules import ValidationReport
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import Err, Ok
from modules.shared.src.common.taxonomy_common_vo import ResultBox
from modules.system.src.capabilities_support import E
from modules.shared.src.common.taxonomy_common_vo import Timestamp
from modules.shared.src.animator.taxonomy_animator_vo import Alignment, LayoutDirection, Speed
from modules.shared.src.common.taxonomy_common_vo import (
    Angle,
    Rect2D,
    Size,
    Transform2D,
)
from modules.shared.src.animator.taxonomy_animator_camera_vo import PixelDimension, Vector2D
from modules.shared.src.animator.taxonomy_animator_domain_vo import Scale2D, rect
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Opacity
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Color
from modules.shared.src.animator.taxonomy_animator_camera_vo import Resolution
from modules.shared.src.animator.taxonomy_animator_entity import RevealMask
from modules.shared.src.common.taxonomy_common_vo import DotsPerInch
from modules.system.src.contract_system_protocol import Viewport as ViewportEntity
from modules.shared.src.common.taxonomy_common_vo import Duration, FrameRate
from modules.shared.src.common.taxonomy_common_vo import AssetType
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import PsdIntegrityConstraints, SpecPsdIntegrity
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import PsdComplianceLevel
from modules.shared.src.common.taxonomy_common_vo import PsdValidationResult
from modules.shared.src.common.taxonomy_common_vo import CameraType, RenderableRequirements, TimelineCapability
from modules.shared.src.common.contract_renderable_protocol import SpecRenderable
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import LayerClassification
from modules.shared.src.scripting.taxonomy_scripting_vo import NarrativePerspective
from modules.shared.src.scripting.taxonomy_scripting_vo import SimulationMode
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import LayerManifest
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import ProjectManifest
from modules.shared.src.animator.taxonomy_animator_domain_vo import AnimatorConfig
from modules.shared.src.common.taxonomy_common_vo import EngineState
from modules.shared.src.scripting.taxonomy_scripting_config_vo import RenderConfig
from modules.system.src.capabilities_support import MediaOutputConfig
from modules.system.src.capabilities_domain import DirectorProfile
from modules.shared.src.common.taxonomy_common_vo import EngineProgress
from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerRenderConfig
from modules.system.src.capabilities_support import MediaOutputPath
from modules.system.src.capabilities_support import OutputConfig
from modules.shared.src.animator.taxonomy_animator_domain_vo import PipelineConfig
from modules.compositor.src.agent_director_engine import ProgressCallback
from modules.system.src.agent_orchestrators import PipelineProgress
from modules.compositor.src.capabilities_render_pipeline import PipelineState
from modules.system.src.capabilities_domain import PipelineStatistics
from modules.system.src.infrastructure_event import DispatchedEvent
from modules.shared.src.common.taxonomy_base_event import JobState
from modules.api.src.taxonomy_api_models import RenderJob
from modules.system.src.infrastructure_storage import LoadedDocument
from modules.system.src.agent_system_orchestrator_main import SystemState
from modules.system.src.infrastructure_port_registry import PORT_TYPE_REGISTRY
from modules.system.src.infrastructure_port_registry import RegistryReport
from modules.system.src.capabilities_support import ValidationResult as SystemValidationResult_VO
from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity
from modules.shared.src.animator.taxonomy_animator_camera_entity import CameraEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import BrushCursorEntity, DragCursorEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import DragCursorEntityBase
from modules.shared.src.animator.taxonomy_animator_domain_vo import MaskData
from modules.shared.src.animator.taxonomy_animator_entity import RevealMaskEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import AnimatorEntity
from modules.shared.src.common.taxonomy_base_entity import BaseEntity
from modules.compositor.src.contract_rendering_protocol import WorldAggregate
from modules.shared.src.scripting.taxonomy_scripting_document_entity import DocumentEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import TimelineAggregate
from modules.shared.src.animator.taxonomy_animator_domain_vo import TimelineAggregate as TimelineEntity
from modules.system.src.agent_system_orchestrator_main import EventType
from modules.system.src.agent_orchestrators import Event
from modules.system.src.agent_orchestrators import LifecycleEvent
from modules.system.src.capabilities_rules import HealthEvent
from modules.system.src.capabilities_domain import ProgressEvent
from modules.system.src.capabilities_rules import DecisionEvent
from modules.system.src.capabilities_domain import RenderJobCompletedEvent, RenderJobFailedEvent, RenderProgressEvent
from modules.shared.src.compositor.contract_camera_viewport_port import CameraLike
from modules.shared.src.common.contract_adapter_port import CompositorPort
from modules.shared.src.common.contract_adapter_port import CursorOverlayPort
from modules.shared.src.common.contract_adapter_port import GpuRendererPort
from modules.shared.src.common.contract_adapter_port import LayerCompositorPort
from modules.shared.src.compositor.contract_camera_viewport_port import ViewportLike
from modules.shared.src.common.contract_adapter_port import PsdReaderPort
from modules.shared.src.common.contract_adapter_port import VideoPort
from modules.shared.src.scripting.contract_psd_reader_port import PsdInputPort
from modules.system.src.infrastructure_logging import LogLevel
from modules.shared.src.common.contract_adapter_port import AssetProviderPort
from modules.shared.src.common.contract_adapter_port import CachePort
from modules.shared.src.common.contract_adapter_port import FileSystemPort
from modules.shared.src.common.taxonomy_base_event import DomainEvent
from modules.shared.src.common.contract_adapter_port import LoggerPort
from modules.system.src.contract_system_protocol import EventPayload
from modules.shared.src.common.contract_adapter_port import NotificationPort
from modules.shared.src.common.contract_adapter_port import RandomPort
from modules.shared.src.common.taxonomy_base_entity import T
from modules.shared.src.common.contract_adapter_port import SystemMonitorPort
from modules.shared.src.common.contract_adapter_port import TimePort
from modules.shared.src.common.contract_adapter_port import UIRendererPort
from modules.shared.src.scripting.taxonomy_scripting_asset_vo import AssetContext, AssetMetadata, AssetValidationResult
from modules.shared.src.scripting.contract_agent_asset_manager_protocol import AssetManager
from modules.shared.src.common.taxonomy_common_vo import ValidationIssue
from modules.shared.src.scripting.contract_scripting_protocol import ScriptingAgent
from modules.shared.src.system.contract_system_protocol import SystemGovernor
from modules.shared.src.common.contract_adapter_registry_port import ExternalAdapters
from modules.shared.src.compositor.contract_image_processing_adapter_port import ImageProcessingAdapterProtocol
from modules.shared.src.system.contract_io_adapter_port import IOAdapterProtocol
from modules.shared.src.compositor.contract_media_adapter_port import MediaAdapterProtocol
from modules.shared.src.system.contract_telemetry_adapter_port import TelemetryAdapterProtocol
from modules.shared.src.system.taxonomy_system_config_vo import JobStatus
from modules.system.src.infrastructure_telemetry_batch import TelemetryBatchDTO
from modules.shared.src.scripting.taxonomy_scripting_layer_vo import (
    PsdLayerDataVO as PsdLayerDTO,
)
from modules.system.src.capabilities_rules import CleanupPolicy
from modules.system.src.infrastructure_logging import NullNotifier

try:
    from modules.system.src.capabilities_rules import (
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
from modules.system.src.capabilities_rules import TimeLimitPolicy, TimeoutException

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

from modules.shared.src.system.contract_system_protocol import SystemGovernor as SystemProtocolContract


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


# ---- from contract_protocol.py ----


from modules.shared.src.common.contract_adapter_port import SystemMonitorPort
from modules.shared.src.common.contract_adapter_port import LoggerPort
from modules.shared.src.common.contract_adapter_port import TimePort

__all__ = [
    "SystemMonitorPort",
    "LoggerPort",
    "TimePort",
]


# ---- from contract_protocols.py ----


from typing import Protocol, Optional

# From contract_filesystem_protocol.py - Facade for Filesystem module
# (empty - placeholder for future filesystem contracts)

# From contract_messaging_protocol.py - Facade for Messaging module
# (empty - placeholder for future messaging contracts)

# From contract_scheduling_protocol.py - Facade for Scheduling module
# (empty - placeholder for future scheduling contracts)

# From contract_persistence_protocol.py - Facade for Persistence module
from modules.api.src.taxonomy_api_models import Base


class BrushToolFactoryProtocol:
    pass


class CanvasStateProtocol:
    pass


class ImageProcessorProtocol:
    pass


class IStorageProvider(Protocol):
    """Interface for storage providers."""

    def upload(self, source_path: str, destination_path: str) -> bool:
        """Upload a file from source_path to destination_path."""
        ...

    def download(self, source_path: str, destination_path: str) -> bool:
        """Download a file from source_path to destination_path."""
        ...

    def exists(self, path: str) -> bool:
        """Check if a file exists at the given path."""
        ...

    def delete(self, path: str) -> bool:
        """Delete a file at the given path."""
        ...

    def get_url(self, path: str, expiry_minutes: int = 5) -> str:
        """Get a URL for the file (presigned for S3, local path for local)."""
        ...


__all__ = [
    # Persistence exports
    "Base",
    # Storage protocol
    "IStorageProvider",
]


# ---- from contract_interfaces.py ----


from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, Optional


@dataclass
class EventPayload:
    """Payload untuk event"""

    event_type: str
    data: Any
    timestamp: datetime
    correlation_id: str
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


EventHandler = Callable[[EventPayload], None]


class EventBus(ABC):
    """Interface untuk Event Bus"""

    @abstractmethod
    def publish(self, event_type: str, data: Any) -> str:
        """Publish event ke bus"""
        pass

    @abstractmethod
    def subscribe(self, event_type: str, handler: EventHandler) -> Callable:
        """Subscribe ke event tertentu"""
        pass

    @abstractmethod
    def unsubscribe(self, event_type: str, handler: EventHandler) -> bool:
        """Unsubscribe handler dari event"""
        pass

    @abstractmethod
    def clear_subscribers(self, event_type: Optional[str] = None) -> None:
        """Clear semua subscribers"""
        pass


# ---- from taxonomy_action_result_vo.py ----


from typing import List, Optional



def create_success_result(
    action_id: str, affected: Optional[List[str]] = None
) -> ActionResult:
    """Create a successful ActionResult."""
    return ActionResult(
        success=True, action_id=action_id, affected_ids=tuple(affected or [])
    )


def create_failure_result(action_id: str, message: str) -> ActionResult:
    """Create a failed ActionResult."""
    return ActionResult(success=False, action_id=action_id, error_message=message)


def describe_action_result(result: ActionResult) -> str:
    """Get a user-friendly summary of the action result."""
    status = "Success" if result.success else f"Failure ({result.error_message})"
    return f"Action {result.action_id}: {status} [{result.execution_time_ms:.1f}ms]"
