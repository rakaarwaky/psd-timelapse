# PURPOSE: Scripting domain events: PSD parsed, layer analyzed

from __future__ import annotations

from dataclasses import dataclass, field

from ..common.taxonomy_common_constant import LayerId, Timestamp, Uuid, ColorMode
from ..common.taxonomy_base_vo import ContentType
from ..common.taxonomy_base_event import (
    BaseDomainEvent,
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    ScriptingEventName,
    JobId,
    Filename,
    PhaseName,
    ErrorCode,
    ErrorMessage,
    ActionCount,
    DurationMs,
    LayerCount,
    LayerNameValue,
    DecisionCount,
    Dimensions2D,
)
from ..common.taxonomy_common_constant import ColorMode


@dataclass(frozen=True)
class PSDParsedEvent:
    """Public event: PSD file successfully parsed."""

    job_id: JobId
    filename: Filename
    dimensions: Dimensions2D
    layer_count: LayerCount
    color_mode: ColorMode
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.PSD_PARSED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "filename": self.filename.value,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
                "layers": self.layer_count.count,
                "color_mode": self.color_mode.value,
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class LayerAnalyzedEvent:
    """Public event: Individual layer analysis completed."""

    job_id: JobId
    layer_id: LayerId
    layer_name: LayerNameValue
    content_type: ContentType
    has_mask: bool
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.LAYER_ANALYZED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "name": self.layer_name,
                "type": self.content_type.value,
                "has_mask": self.has_mask,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class TimelineGeneratedEvent:
    """Public event: Animation timeline successfully generated."""

    job_id: JobId
    total_actions: ActionCount
    duration: DurationMs
    layer_count: LayerCount
    narrative_decisions: DecisionCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.TIMELINE_GENERATED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "actions": self.total_actions.count,
                "duration_ms": self.duration.value,
                "layers": self.layer_count.count,
                "decisions": self.narrative_decisions.count,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class ScriptingFailedEvent:
    """Public event: Scripting pipeline failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    phase: PhaseName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.SCRIPTING_FAILED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            severity=EventSeverity.ERROR,
            data={
                "job_id": str(self.job_id),
                "error_code": self.error_code.value,
                "error_message": self.error_message.value,
                "phase": self.phase.value,
            },
            job_id=str(self.job_id),
        )


__all__ = [
    "PSDParsedEvent",
    "LayerAnalyzedEvent",
    "TimelineGeneratedEvent",
    "ScriptingFailedEvent",
]
