"""
Module: shared.scripting

Purpose:
    Shared types for the scripting feature (narrative, temperament, events, document, assets).
"""

from .taxonomy_scripting_vo import (
    NarrativePerspective,
    FidelitySimulationMode,
    NarrativeDecision,
    PlanningContext,
    SequencePlan,
    TimelineValue,
    TransitionValue,
    RenderSegmentValue,
    HistoryEntry,
    DesignNarrative,
    SimulationMode,
    RevealStyle,
    EasingFunction,
    SequencingStrategy,
    AnimationPlan,
)
from .taxonomy_scripting_temperament_vo import (
    TemperamentStyle,
    SpeedProfile,
    HesitationProfile,
    VariationMode,
    VariationProfile,
    AlgorithmicTemperament,
)
from .taxonomy_scripting_event import (
    PSDParsedEvent,
    LayerAnalyzedEvent,
    TimelineGeneratedEvent,
    ScriptingFailedEvent,
)
from .taxonomy_scripting_decision_event import (
    LayerClassifiedEvent,
    NarrativePlannedEvent,
    TimelineOrderedEvent,
    DecisionOverriddenEvent,
)
from .taxonomy_scripting_temperament_event import (
    TemperamentAppliedEvent,
    HesitationOccurredEvent,
    VariationAddedEvent,
    SpeedChangedEvent,
)
from .taxonomy_scripting_document_vo import (
    BaseValueObject,
    ByteSize,
    Color,
    ColorMode,
    DocumentConfig,
    FilePath,
    IdentityMetadata,
    LayerId,
    Opacity,
    PersistentIdentity,
    Timestamp,
    Uuid,
    WorldId,
)
from .taxonomy_scripting_document_entity import (
    DocumentEntity,
    LayerEntity,
    ChangeEntry,
)
from .taxonomy_scripting_document_error import (
    PSDParseErrorCategory,
    PSDFileNotFoundError,
    PSDFileTooLargeError,
    UnsupportedFormatError,
    PSDParseFailedError,
    LayerExtractionFailedError,
    PSDParseTimeoutError,
)
from .taxonomy_scripting_asset_vo import (
    AssetValidationResult,
    AssetMetadata,
    AssetContext,
)
from .taxonomy_scripting_config_vo import (
    LayerFilterMode,
    PSDParseConfig,
    RenderConfig,
)
from .contract_layer_classifier_protocol import LayerClassifierProtocol
from .contract_scripting_protocol import ScriptingAgent
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from .contract_narrative_resolver_protocol import NarrativeResolverProtocol
from .contract_timeline_builder_protocol import TimelineBuilderProtocol
from .contract_agent_asset_manager_protocol import AssetManager
from .taxonomy_scripting_shared_vo import Bounds, Layer, Document, Timeline
from .taxonomy_scripting_analysis_vo import (
    ComplexityMetrics,
    ComplexityScore,
    ClassifiedLayer,
    EmotionalBeat,
    CameraKeyframe,
    CameraPlan,
    LayerAnalysis,
    ClassificationResult,
    HierarchyResult,
)
from .taxonomy_scripting_manifest_vo import (
    LayerManifest,
    CompositorManifest,
    ProjectManifest,
)
from .taxonomy_scripting_validation_vo import (
    PsdComplianceLevel,
    Ok,
    Err,
    ResultBox,
    ValidationRule,
    ModuleValidationReport,
    SpecPsdIntegrity,
    SpecRenderable,
    PsdIntegrityConstraints,
    ValidationRuleValue,
    ScriptDirectorConfig,
)
from .taxonomy_scripting_timeline_vo import (
    BrushPathType,
    CameraType,
    TimelineEntity,
    TimelineAction,
    ViewportEntity,
    CameraAction,
    MotionPath,
    RenderSegment,
    SmartAction,
)
from .taxonomy_scripting_constant import (
    STATUS_OK,
    STATUS_ERROR,
    STATUS_MISSING,
)

__all__ = [
    # constants
    "STATUS_OK",
    "STATUS_ERROR",
    "STATUS_MISSING",
    # narrative / planning VOs
    "NarrativePerspective",
    "FidelitySimulationMode",
    "NarrativeDecision",
    "PlanningContext",
    "SequencePlan",
    "TimelineValue",
    "TransitionValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "DesignNarrative",
    "SimulationMode",
    "RevealStyle",
    "EasingFunction",
    "SequencingStrategy",
    "AnimationPlan",
    # temperament VOs
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
    # events
    "PSDParsedEvent",
    "LayerAnalyzedEvent",
    "TimelineGeneratedEvent",
    "ScriptingFailedEvent",
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
    "TemperamentAppliedEvent",
    "HesitationOccurredEvent",
    "VariationAddedEvent",
    "SpeedChangedEvent",
    # document VOs
    "BaseValueObject",
    "ByteSize",
    "Color",
    "ColorMode",
    "DocumentConfig",
    "FilePath",
    "IdentityMetadata",
    "LayerId",
    "Opacity",
    "PersistentIdentity",
    "Timestamp",
    "Uuid",
    "WorldId",
    # entities
    "DocumentEntity",
    "LayerEntity",
    "ChangeEntry",
    # errors
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
    # asset VOs
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
    # config VOs
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderConfig",
    # protocols
    "LayerClassifierProtocol",
    "ScriptingAgent",
    "ScriptingAggregate",
    "LayerAnalyzerProtocol",
    "NarrativeResolverProtocol",
    "TimelineBuilderProtocol",
    "AssetManager",
    # shared VOs
    "Bounds",
    "Layer",
    "Document",
    "Timeline",
    # analysis VOs
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
    "LayerAnalysis",
    "ClassificationResult",
    "HierarchyResult",
    # manifest VOs
    "LayerManifest",
    "CompositorManifest",
    "ProjectManifest",
    # validation VOs
    "PsdComplianceLevel",
    "Ok",
    "Err",
    "ResultBox",
    "ValidationRule",
    "ModuleValidationReport",
    "SpecPsdIntegrity",
    "SpecRenderable",
    "PsdIntegrityConstraints",
    "ValidationRuleValue",
    "ScriptDirectorConfig",
    # timeline VOs
    "BrushPathType",
    "CameraType",
    "TimelineEntity",
    "TimelineAction",
    "ViewportEntity",
    "CameraAction",
    "MotionPath",
    "RenderSegment",
    "SmartAction",
]
