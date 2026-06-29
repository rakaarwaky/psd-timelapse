"""Goal: Algorithmic temperament events — speed, hesitation, variation."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.domain.Base.Base_vo import LayerId
from src.domain.Document.Document_vo import Timestamp
from src.domain.Events.EventTypes_vo import (
    EventPayload,
    EventCategory,
    EventSource,
    TemperamentEventName,
    JobId,
    TemperamentName,
    SpeedValue,
    IntensityValue,
    FrameIndex,
    FrameDuration,
    ReasonText,
)
from src.domain.Narrative.Narrative_temperament import VariationMode


# ── Temperament Applied Event ──


@dataclass(frozen=True)
class TemperamentAppliedEvent:
    """Public event: Algorithmic temperament applied to animation."""

    job_id: JobId
    style: TemperamentName
    speed: SpeedValue
    variation_intensity: IntensityValue
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.TEMPERAMENT_APPLIED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": str(self.job_id),
                "style": self.style.value,
                "speed": self.speed.value,
                "variation": self.variation_intensity.value,
            },
            job_id=str(self.job_id),
        )


# ── Hesitation Occurred Event ──


@dataclass(frozen=True)
class HesitationOccurredEvent:
    """Public event: Hesitation introduced into animation."""

    job_id: JobId
    layer_id: LayerId
    frame_number: FrameIndex
    hesitation_duration: FrameDuration
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.HESITATION_OCCURRED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "frame": self.frame_number.value,
                "hesitation_frames": self.hesitation_duration.value,
            },
            job_id=str(self.job_id),
        )


# ── Variation Added Event ──


@dataclass(frozen=True)
class VariationAddedEvent:
    """Public event: Organic variation added to animation."""

    job_id: JobId
    layer_id: LayerId
    variation_mode: VariationMode
    variation_intensity: IntensityValue
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.VARIATION_ADDED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "mode": self.variation_mode,
                "intensity": self.variation_intensity,
            },
            job_id=str(self.job_id),
        )


# ── Speed Changed Event ──


@dataclass(frozen=True)
class SpeedChangedEvent:
    """Public event: Animation speed changed due to temperament."""

    job_id: JobId
    layer_id: LayerId
    from_speed: SpeedValue
    to_speed: SpeedValue
    reason: ReasonText
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=TemperamentEventName.SPEED_CHANGED,
            category=EventCategory.TEMPERAMENT,
            source=EventSource.TEMPERAMENT_ENGINE,
            data={
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "from_speed": self.from_speed,
                "to_speed": self.to_speed,
                "reason": self.reason,
            },
            job_id=str(self.job_id),
        )


__all__ = [
    "TemperamentAppliedEvent",
    "HesitationOccurredEvent",
    "VariationAddedEvent",
    "SpeedChangedEvent",
]
