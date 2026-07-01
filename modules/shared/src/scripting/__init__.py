"""
Module: shared.scripting

Tujuan:
    Menyediakan shared types untuk scripting feature (narrative, temperament, events).

Masalah:
    Scripting types perlu diakses oleh module scripting dan module lain yang membutuhkan
    narrative/temperament types.

Solusi:
    Mendefinisikan shared types dengan naming convention AES di subfolder scripting.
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
from .contract_layer_classifier_protocol import LayerClassifierProtocol
from .contract_scripting_protocol import ScriptingAgent
from .contract_scripting_aggregate import ScriptingAggregate
from .contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from .contract_narrative_resolver_protocol import NarrativeResolverProtocol
from .contract_timeline_builder_protocol import TimelineBuilderProtocol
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
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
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
    "LayerClassifierProtocol",
    "ScriptingAgent",
    "ScriptingAggregate",
    "LayerAnalyzerProtocol",
    "NarrativeResolverProtocol",
    "TimelineBuilderProtocol",
    "Bounds",
    "Layer",
    "Document",
    "TimelineAction",
    "Timeline",
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
]
