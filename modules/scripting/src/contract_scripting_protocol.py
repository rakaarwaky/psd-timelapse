"""
Module: _01_scripting/scripting_protocol.py

Tujuan:
    Contract Definition untuk Scripting: Manajemen pipeline transformasi PSD menjadi instruksi animasi (Scripting).

Masalah:
    Dibutuhkan pemisahan antara definisi interface dan implementasi logic.

Solusi:
    Mendefinisikan protokol (interface) yang harus dipatuhi oleh layanan dalam sub-modul Scripting.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TypeVar

# Core Primitives
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    AssetId,
    LayerId,
    TimelineId,
    WorldId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.psd import LayerKind
from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    Err,
    Ok,
    ResultBox,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Vector2D,
)

# Visual
from src.core._01_taxonomy._01_value_objects._02_visual.opacity_value import Opacity
from src.core._01_taxonomy._01_value_objects._02_visual.orientation import Orientation

# Spatial
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    SpatialDimension,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    Viewport as ViewportEntity,
)

# Temporal
from src.core._01_taxonomy._01_value_objects._04_temporal.animation_plan import (
    AnimationPlan,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.duration import Duration
from src.core._01_taxonomy._01_value_objects._04_temporal.frame_rate import FrameRate
from src.core._01_taxonomy._01_value_objects._04_temporal.keyframe import Keyframe
from src.core._01_taxonomy._01_value_objects._04_temporal.sequencing_strategy import (
    SequencingStrategy,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_motion_path import (
    MotionPath,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.temporal_types import (
    EasingFunction,
)

# PSD
from src.core._01_taxonomy._01_value_objects._05_psd.asset_type import AssetType
from src.core._01_taxonomy._01_value_objects._05_psd.integrity_constraints import (
    PsdIntegrityConstraints,
    SpecPsdIntegrity,
)
from src.core._01_taxonomy._01_value_objects._05_psd.psd_file import PsdFile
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

# Narrative
from src.core._01_taxonomy._01_value_objects._06_narrative.classification import (
    Classification,
    ClassificationType,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.classification_result import (
    ClassificationResult,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.content_type import (
    ContentType,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.design_narrative import (
    BaseDesignNarrative,
    DesignNarrative,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.hierarchy_result import (
    HierarchyResult,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.history import ChangeEntry
from src.core._01_taxonomy._01_value_objects._06_narrative.intent_arbiter import (
    GuardIntentOverride,
    IntentArbiter,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.layer_classification import (
    LayerClassification,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.mask_sample import MaskSample
from src.core._01_taxonomy._01_value_objects._06_narrative.mask_types import (
    NarrativeMaskType,
    RevealStrategy,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.narrative_decision import (
    NarrativeDecision,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.narrative_perspective import (
    NarrativePerspective,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.planning_context import (
    ContextPlanning,
    PlanningStage,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.pre_production import (
    Timeline,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.pre_production_types import (
    BaseRenderSegment,
    BaseTimeline,
    BaseValidationRule,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.project_manifest_entry import (
    ManifestEntry,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.project_manifest_types import (
    ArtifactType as ManifestArtifactType,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.project_manifest_types import (
    ManifestLevel,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.render_segment_value import (
    RenderSegment,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.revelation_type import (
    NarrativeRevelation,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.scripting_constants import (
    BACKGROUND_COVERAGE_THRESHOLD,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    MANIFEST_HEADER,
    MAX_DURATION,
    MIN_DURATION,
    SCRIPTING_MODULE_NAME,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.sequence_plan_value import (
    SequencePlan,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.simulation_mode import (
    SimulationMode,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.transition_value import (
    LayerTransition,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.validation_rule_value import (
    ValidationRule,
)

# Manifest
from src.core._01_taxonomy._01_value_objects._07_manifest.compositor_manifest_value import (
    CompositorManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.layer_manifest_value import (
    LayerManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.project import (
    PROJECT_KEY_PATTERN,
    ProjectDescriptor,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.project_manifest import (
    ProjectManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.quality_preset import (
    QualityPreset,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.render_manifest_value import (
    RenderLayerManifest,
    RenderManifest,
)

# Mechanics
from src.core._01_taxonomy._01_value_objects._08_mechanics.actor import (
    ActorProfile,
    ActorRole,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.emotional_state import (
    EmotionalState,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.execution_substrate import (
    ExecutionSubstrate,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.layer_analysis import (
    LayerAnalysis,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.performance_logic_spec import (
    PerformanceLogicSpec,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.psychological_timing import (
    BasePsychologicalTiming,
    PsychologicalTimingParams,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.semantic_zoom_result import (
    ZoomExecutionResult,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.semantic_zoom_types import (
    BaseZoomIntent,
    ZoomNarrativePurpose,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.substrate_capabilities import (
    SubstrateCapabilities,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.temperament_types import (
    BaseAlgorithmicTemperament,
    BaseTemperamentProfile,
)

# Animation
from src.core._01_taxonomy._01_value_objects._09_animation import (
    Action,
    ActionHint,
    BrushPathType,
    PathDirection,
    RevealStyle,
    SmartAction,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timing_constants import (
    BRUSH_DURATION,
    DEFAULT_ACTION_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
)

# Config
from src.core._01_taxonomy._01_value_objects._10_config import (
    AnimatorConfig,
    EngineState,
    MediaOutputConfig,
    ProducerConfig,
    RenderConfig,
    ScriptDirectorConfig,
    SystemConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.video_constants import (
    FPS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
)

# Rendering
from src.core._01_taxonomy._01_value_objects._14_rendering.loop_data import (
    RenderLoopContext,
)

# Entities
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity
from src.core._01_taxonomy._02_entities._03_layer.visual_layer import VisualLayer
from src.core._01_taxonomy._02_entities._04_camera import CameraEntity
from src.core._01_taxonomy._02_entities._04_camera.camera_action_value import (
    CameraAction,
)

# Aggregates
from src.core._01_taxonomy._03_aggregates._00_world import WorldAggregate as WorldEntity
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate as TimelineEntity,
)

# Events
# (ProgressEvent unused in scripting)
# Contracts & Agents
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.gpu_renderer_port import (
    GpuRendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.psd_reader_port import (
    PsdLayerInfo,
    PsdReaderPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import VideoPort
from src.core._01_taxonomy._05_contracts._01_ports.primary.psd_input_port import (
    PsdInputPort,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_asset_manager import (
    ValidationIssue,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_compositor import (
    CompositorAgent,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_renderer import (
    Renderer as RendererAgent,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_scripting import (
    ScriptingAgent,
)
from src.core._01_taxonomy._05_contracts._03_protocols.animator_protocol import (
    AnimatorProtocol,
)

# DTOs
from src.core._01_taxonomy._07_dtos._01_psd.layer import PsdLayerDTO

# Policies
from src.core._01_taxonomy._08_policies.Policy_Tangible_Revelation import (
    PolicyTangibleRevelation,
)
from src.core._02_capabilities._01_scripting._99_ops.pre_production_ops import (
    create_empty_timeline,
    describe_pre_production,
    get_module_version,
)
from src.core._02_capabilities._01_scripting._99_ops.temperament_ops import (
    get_temperament_from_string,
    temperament_to_dict,
)

# CROSS-CAPABILITY REFERENCING (Should be limited)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositorProtocol,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    RenderingProtocol,
)

TAXONOMY_STATUS = {
    "PsdInputPort": "ACTIVE",
    "ScriptingAgent": "ACTIVE",
    "LayerId": "ACTIVE",
    "AssetId": "ACTIVE",
    "TimelineId": "ACTIVE",
    "WorldId": "ACTIVE",
    "PsdLayerDTO": "ACTIVE",
    "LayerEntity": "ACTIVE",
    "Timeline": "ACTIVE",
    "AnimationPlan": "RESERVED",
    "SimulationMode": "RESERVED",
    "IntentArbiter": "RESERVED",
    "GuardIntentOverride": "RESERVED",
    "ContextPlanning": "RESERVED",
}

TAXONOMY_STATUS_REASON = {
    "PsdInputPort": "Currently used for importing PSD files and metadata.",
    "ScriptingAgent": "Core agent for scripting orchestration.",
    "LayerId": "Used for layer identification in scripts.",
    "AssetId": "Used for identifying external assets.",
    "TimelineId": "Used for timeline synchronization.",
    "WorldId": "Used for scene context identification.",
    "PsdLayerDTO": "Standard data transfer object for layer information.",
    "LayerEntity": "Domain entity representing a PSD layer.",
    "Timeline": "Domain aggregate for managing temporary structures.",
    "AnimationPlan": "Internal plan for animation sequences, reserved for animator integration.",
    "SimulationMode": "Reserved for future script simulation features.",
    "IntentArbiter": "Reserved for future intent-based script overrides.",
    "GuardIntentOverride": "Reserved for future intent guardrail features.",
    "ContextPlanning": "Reserved for future planning stage context.",
}

# Aliases & Logic Extensions
ActionType = RevealStyle
LayerType = LayerKind
WorldAggregate = WorldEntity
T = TypeVar("T")

SequencePlanValue = SequencePlan
RenderSegmentValue = RenderSegment
ValidationRuleValue = ValidationRule


def ScriptingProtocol(*args, **kwargs):
    """Classless compatibility factory for protocol namespace."""
    _obj = SimpleNamespace(_capability_name="ScriptingProtocol")
    from src.core._01_taxonomy._05_contracts._02_agents.agent_scripting import (
        ScriptingAgent as ScriptingProtocolContract,
    )

    _obj.contract = ScriptingProtocolContract
    return _obj


__all__ = [
    "Action",
    "ActionHint",
    "ActionType",
    "AnimatorConfig",
    "ActorProfile",
    "ActorRole",
    "AnimationPlan",
    "AnimatorProtocol",
    "AssetId",
    "AssetType",
    "BACKGROUND_COVERAGE_THRESHOLD",
    "BaseAlgorithmicTemperament",
    "BaseDesignNarrative",
    "BasePSDMandate",
    "BasePsychologicalTiming",
    "BaseRenderSegment",
    "BaseTemperamentProfile",
    "BaseTimeline",
    "BaseValidationRule",
    "BaseZoomIntent",
    "BRUSH_DURATION",
    "BrushPathType",
    "CameraAction",
    "CameraType",
    "CameraEntity",
    "ChangeEntry",
    "Classification",
    "ClassificationResult",
    "ClassificationType",
    "CompositorAgent",
    "CompositorManifest",
    "CompositorPort",
    "CompositorProtocol",
    "ContentType",
    "ContextPlanning",
    "create_empty_timeline",
    "DEFAULT_ACTION_DURATION",
    "describe_pre_production",
    "DesignNarrative",
    "DRAG_DURATION",
    "Duration",
    "EasingFunction",
    "EmotionalState",
    "EngineState",
    "Err",
    "ExecutionSubstrate",
    "FADE_DURATION",
    "FPS",
    "FrameRate",
    "get_module_version",
    "get_temperament_from_string",
    "GpuRendererPort",
    "GuardIntentOverride",
    "HierarchyResult",
    "HOLD_DURATION",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "ImageProcessingPort",
    "IntentArbiter",
    "INTRO_DURATION",
    "Keyframe",
    "LayerAnalysis",
    "LayerClassification",
    "LayerEntity",
    "LayerId",
    "LayerKind",
    "LayerManifest",
    "LayerTransition",
    "LayerType",
    "ManifestArtifactType",
    "ManifestEntry",
    "ManifestLevel",
    "MANIFEST_HEADER",
    "MaskSample",
    "MAX_DURATION",
    "MediaOutputConfig",
    "MIN_DURATION",
    "ModuleValidationReport",
    "MotionPath",
    "NarrativeDecision",
    "NarrativeMaskType",
    "NarrativePerspective",
    "NarrativeRevelation",
    "Ok",
    "Opacity",
    "Orientation",
    "OUTRO_DURATION",
    "PathDirection",
    "PerformanceLogicSpec",
    "PlanningStage",
    "PolicyTangibleRevelation",
    "ProducerConfig",
    "PROJECT_KEY_PATTERN",
    "ProjectDescriptor",
    "ProjectManifest",
    "PsdComplianceLevel",
    "PsdFile",
    "PsdInputPort",
    "PsdIntegrityConstraints",
    "PsdLayerDTO",
    "PsdLayerInfo",
    "PsdMandate",
    "PsdReaderPort",
    "PsdValidationResult",
    "PsychologicalTimingParams",
    "QualityPreset",
    "RenderConfig",
    "RenderLayerManifest",
    "RenderManifest",
    "RenderingProtocol",
    "RenderLoopContext",
    "RendererAgent",
    "ScriptingAgent",
    "ScriptDirectorConfig",
    "RenderSegment",
    "RenderSegmentValue",
    "SpatialDimension",
    "RenderableRequirements",
    "ResultBox",
    "RevealStrategy",
    "RevealStyle",
    "RoleValidationResult",
    "SCRIPTING_MODULE_NAME",
    "ScriptingProtocol",
    "SequencePlan",
    "SequencePlanValue",
    "SequencingStrategy",
    "SimulationMode",
    "SmartAction",
    "SpecPsdIntegrity",
    "SpecRenderable",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "SystemConfig",
    "SubstrateCapabilities",
    "temperament_to_dict",
    "Timeline",
    "TimelineAction",
    "TimelineCapability",
    "TimelineEntity",
    "TimelineId",
    "ValidationIssue",
    "ValidationRule",
    "ValidationRuleValue",
    "VERTICAL_ASPECT_RATIO_THRESHOLD",
    "VIDEO_HEIGHT",
    "VIDEO_WIDTH",
    "VideoPort",
    "Vector2D",
    "ViewportEntity",
    "VisualLayer",
    "WorldAggregate",
    "WorldEntity",
    "WorldId",
    "ZoomExecutionResult",
    "ZoomNarrativePurpose",
]
