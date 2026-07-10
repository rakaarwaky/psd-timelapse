# PURPOSE: Temperament-related domain events

from dataclasses import dataclass, field

# Cross-domain imports
from ..common.taxonomy_base_event import (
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
from .taxonomy_scripting_temperament_vo import VariationMode
from ..common.taxonomy_common_vo import Timestamp, LayerId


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
                "job_id": self.job_id.value,
                "style": self.style.value,
                "speed": self.speed.value,
                "variation": self.variation_intensity.value,
            },
            job_id=self.job_id.value,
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
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "frame": self.frame_number.value,
                "hesitation_frames": self.hesitation_duration.value,
            },
            job_id=self.job_id.value,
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
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "mode": self.variation_mode.value,
                "intensity": self.variation_intensity.value,
            },
            job_id=self.job_id.value,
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
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "from_speed": self.from_speed.value,
                "to_speed": self.to_speed.value,
                "reason": self.reason.value,
            },
            job_id=self.job_id.value,
        )


__all__ = [
    "TemperamentAppliedEvent",
    "HesitationOccurredEvent",
    "VariationAddedEvent",
    "SpeedChangedEvent",
]
