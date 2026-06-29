"""Scripting events — domain events for PSD processing and timeline generation lifecycle."""

from dataclasses import dataclass
from typing import Any, Dict, Optional

from modules.shared.src.common.taxonomy_base_event import (
    EventCategory,
    EventPayload,
    EventSeverity,
    EventSource,
    ScriptingEventName,
)
from modules.shared.src.common.taxonomy_common_types import Uuid
from .taxonomy_scripting_vo import (
    ClassificationReasonVO,
    LayerCountVO,
    LayerNameVO,
    NarratorVO,
    PsdFilePathVO,
    ProjectKeyVO,
    RevealStyleVO,
)


@dataclass(frozen=True)
class PsdParsedEvent:
    """Emitted when a PSD file is successfully parsed."""

    file_path: PsdFilePathVO
    layer_count: LayerCountVO
    correlation_id: Optional[Uuid] = None

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.PSD_PARSED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "file_path": self.file_path.value,
                "layer_count": self.layer_count.value,
            },
            correlation_id=self.correlation_id,
        )


@dataclass(frozen=True)
class LayerAnalyzedEvent:
    """Emitted when a layer is analyzed for animation potential."""

    layer_name: LayerNameVO
    coverage_ratio: float
    orientation: NarratorVO
    correlation_id: Optional[Uuid] = None

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.LAYER_ANALYZED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "layer_name": self.layer_name.value,
                "coverage_ratio": self.coverage_ratio,
                "orientation": self.orientation.value,
            },
            correlation_id=self.correlation_id,
        )


@dataclass(frozen=True)
class LayerClassifiedEvent:
    """Emitted when a layer is classified with a reveal style."""

    layer_name: LayerNameVO
    reveal_style: RevealStyleVO
    reason: ClassificationReasonVO
    correlation_id: Optional[Uuid] = None

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.LAYER_CLASSIFIED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "layer_name": self.layer_name.value,
                "reveal_style": self.reveal_style.value,
                "reason": self.reason.value,
            },
            correlation_id=self.correlation_id,
        )


@dataclass(frozen=True)
class TimelineGeneratedEvent:
    """Emitted when a timeline is generated from classified layers."""

    segment_count: int
    total_frames: int
    project_key: Optional[ProjectKeyVO] = None
    correlation_id: Optional[Uuid] = None

    def to_payload(self) -> EventPayload:
        data: Dict[str, Any] = {
            "segment_count": self.segment_count,
            "total_frames": self.total_frames,
        }
        if self.project_key:
            data["project_key"] = self.project_key.value
        return EventPayload.create(
            event_type=ScriptingEventName.TIMELINE_GENERATED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data=data,
            correlation_id=self.correlation_id,
        )


@dataclass(frozen=True)
class ScriptingFailedEvent:
    """Emitted when a scripting operation fails."""

    error_message: NarratorVO
    phase: NarratorVO
    correlation_id: Optional[Uuid] = None

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ScriptingEventName.SCRIPTING_FAILED,
            category=EventCategory.SCRIPTING,
            source=EventSource.SCRIPTING_CAPABILITY,
            data={
                "error_message": self.error_message.value,
                "phase": self.phase.value,
            },
            severity=EventSeverity.ERROR,
            correlation_id=self.correlation_id,
        )
