"""
Module: shared.scripting

Purpose:
    Shared types for the scripting feature (narrative, temperament, events, document, assets).
"""

from .taxonomy_scripting_vo import (
    NarrativePerspective,
    SimulationMode,
    NarrativeDecision,
    PlanningContext,
    SequencePlan,
    TimelineValue,
    TransitionValue,
    RenderSegmentValue,
    HistoryEntry,
    DesignNarrative,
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
from .taxonomy_scripting_document_entity import DocumentEntity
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
    RenderBackend,
    RenderConfig,
)
from .contract_layer_classifier_protocol import LayerClassifierProtocol
from .contract_scripting_protocol import ScriptingAgent
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from .contract_narrative_resolver_protocol import NarrativeResolverProtocol
from .contract_timeline_builder_protocol import TimelineBuilderProtocol
from .contract_agent_asset_manager_protocol import AssetManager
from .taxonomy_scripting_shared_vo import (
    Bounds,
    Layer,
    Document,
    TimelineAction,
    Timeline,
)
from .taxonomy_scripting_analysis_vo import (
    ComplexityMetrics,
    ComplexityScore,
    ClassifiedLayer,
    EmotionalBeat,
    CameraKeyframe,
    CameraPlan,
)

__all__ = [
    # Narrative VOs
    "NarrativePerspective",
    "SimulationMode",
    "NarrativeDecision",
    "PlanningContext",
    "SequencePlan",
    "TimelineValue",
    "TransitionValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "DesignNarrative",
    # Temperament VOs
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
    # Events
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
    # Document VOs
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
    # Document Entity
    "DocumentEntity",
    # Document Errors
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
    # Asset VOs
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
    # Config VOs
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderBackend",
    "RenderConfig",
    # Protocols
    "LayerClassifierProtocol",
    "ScriptingAgent",
    "ScriptingAggregate",
    "LayerAnalyzerProtocol",
    "NarrativeResolverProtocol",
    "TimelineBuilderProtocol",
    "AssetManager",
    # Shared VOs
    "Bounds",
    "Layer",
    "Document",
    "TimelineAction",
    "Timeline",
    # Analysis VOs
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
]
