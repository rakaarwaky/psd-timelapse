"""Goal: Decision events — AI/narrative decisions, layer classification."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from src.taxonomy.Base.Base_vo import LayerId, ContentType
from src.taxonomy.Document.Document_vo import Timestamp
from src.taxonomy.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    DecisionEventName,
    JobId,
    NarrativeStyle,
    TemperamentName,
    Reason,
    LayerNameValue,
    ConfidenceScore,
    DecisionType,
    ActCount,
    ReasoningText,
    OriginalValue,
    OverriddenValue,
)


@dataclass(frozen=True)
class LayerClassifiedEvent:
    """Public event: Layer classified by AI analysis."""

    job_id: JobId
    layer_id: LayerId
    layer_name: LayerNameValue
    predicted_type: ContentType
    confidence: ConfidenceScore
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=DecisionEventName.LAYER_CLASSIFIED,
            category=EventCategory.DECISION,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "name": self.layer_name.value,
                "type": self.predicted_type.value,
                "confidence": self.confidence.value,
            },
            job_id=str(self.job_id),
        )

    @property
    def is_confident(self) -> bool:
        return self.confidence.value > 0.7


@dataclass(frozen=True)
class NarrativePlannedEvent:
    """Public event: Narrative plan generated."""

    job_id: JobId
    narrative_style: NarrativeStyle
    total_acts: ActCount
    temperament: TemperamentName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=DecisionEventName.NARRATIVE_PLANNED,
            category=EventCategory.DECISION,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "style": self.narrative_style.value,
                "acts": self.total_acts.value,
                "temperament": self.temperament.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class TimelineOrderedEvent:
    """Public event: Layer ordering determined for timeline."""

    job_id: JobId
    layer_order: List[str]
    reasoning: ReasoningText
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=DecisionEventName.TIMELINE_ORDERED,
            category=EventCategory.DECISION,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "order": self.layer_order,
                "reasoning": self.reasoning.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class DecisionOverriddenEvent:
    """Public event: AI decision overridden by user or system."""

    job_id: JobId
    decision_type: DecisionType
    original_value: OriginalValue
    overridden_value: OverriddenValue
    reason: Reason
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=DecisionEventName.DECISION_OVERRIDDEN,
            category=EventCategory.DECISION,
            source=EventSource.AGENT,
            severity=EventSeverity.WARNING,
            data={
                "job_id": str(self.job_id),
                "decision_type": self.decision_type.value,
                "original": self.original_value.value,
                "overridden": self.overridden_value.value,
                "reason": self.reason.value,
            },
            job_id=str(self.job_id),
        )


__all__ = [
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
]
