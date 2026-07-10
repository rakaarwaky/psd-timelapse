# PURPOSE: Decision-related domain events

from dataclasses import dataclass, field

from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    ScriptingEventName,
    JobId,
    LayerId,
)
from ..common.taxonomy_common_vo import Timestamp


@dataclass(frozen=True)
class LayerClassifiedEvent:
    """Public event: Layer classified successfully."""

    job_id: JobId
    layer_id: LayerId
    category: str
    reason: str
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.LAYER_CLASSIFIED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "category": self.category,
                "reason": self.reason,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class NarrativePlannedEvent:
    """Public event: Narrative planned successfully."""

    job_id: JobId
    narrative_arc: str
    temperament: str
    layer_count: int
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.NARRATIVE_PLANNED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "narrative_arc": self.narrative_arc,
                "temperament": self.temperament,
                "layer_count": self.layer_count,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class TimelineOrderedEvent:
    """Public event: Timeline actions ordered."""

    job_id: JobId
    action_count: int
    total_duration: float
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.TIMELINE_ORDERED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "action_count": self.action_count,
                "total_duration": self.total_duration,
            },
            job_id=self.job_id.value,
        )


@dataclass(frozen=True)
class DecisionOverriddenEvent:
    """Public event: A narrative decision was overridden."""

    job_id: JobId
    original_decision: str
    override_reason: str
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.DECISION_OVERRIDDEN,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "original_decision": self.original_decision,
                "override_reason": self.override_reason,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "LayerClassifiedEvent",
    "NarrativePlannedEvent",
    "TimelineOrderedEvent",
    "DecisionOverriddenEvent",
]
