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
from .contract_scripting_protocol import ScriptingProtocol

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
    # Temperament
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
    # Decision events
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
    # Temperament events
    "TemperamentAppliedEvent",
    "HesitationOccurredEvent",
    "VariationAddedEvent",
    "SpeedChangedEvent",
    # Contracts
    "LayerClassifierProtocol",
    "ScriptingProtocol",
]
