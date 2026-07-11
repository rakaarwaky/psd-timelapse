# PURPOSE: Animation domain events

from dataclasses import dataclass, field
from typing import Dict, Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    AnimationEventName,
    JobId,
    TimelineId,
    ActionCount,
    StrokeCount,
    DurationMs,
    Coordinate2D,
    KeyframeCount,
    ErrorCode,
    ErrorMessage,
)
from ..common.taxonomy_common_vo import Timestamp, LayerId, RevealStyle, EasingType


# ── Animation Started Event ──


@dataclass(frozen=True)
class AnimationStartedEvent:
    """Public event: Animation phase started."""

    job_id: JobId
    timeline: TimelineId
    total_actions: ActionCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_STARTED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "timeline_id": self.timeline.value,
                "actions": self.total_actions.value,
            },
            job_id=self.job_id.value,
        )


# ── Brush Stroke Animated Event ──


@dataclass(frozen=True)
class BrushStrokeAnimatedEvent:
    """Public event: Brush stroke animation applied to layer."""

    job_id: JobId
    layer_id: LayerId
    stroke_count: StrokeCount
    duration: DurationMs
    reveal_style: RevealStyle
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.BRUSH_STROKE_ANIMATED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "strokes": self.stroke_count,
                "duration_ms": self.duration.value,
                "reveal_style": self.reveal_style.value,
            },
            job_id=self.job_id.value,
        )


# ── Drag Animated Event ──


@dataclass(frozen=True)
class DragAnimatedEvent:
    """Public event: Drag animation applied to layer."""

    job_id: JobId
    layer_id: LayerId
    start: Coordinate2D
    end: Coordinate2D
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.DRAG_ANIMATED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "start": {"x": self.start.x, "y": self.start.y},
                "end": {"x": self.end.x, "y": self.end.y},
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


# ── Keyframe Interpolated Event ──


@dataclass(frozen=True)
class KeyframeInterpolatedEvent:
    """Public event: Keyframe interpolation completed."""

    job_id: JobId
    layer_id: LayerId
    keyframe_count: KeyframeCount
    easing: EasingType
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.KEYFRAME_INTERPOLATED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "layer_id": self.layer_id.value,
                "keyframes": self.keyframe_count,
                "easing": self.easing.value,
            },
            job_id=self.job_id.value,
        )


# ── Animation Completed Event ──


@dataclass(frozen=True)
class AnimationCompletedEvent:
    """Public event: Animation phase completed."""

    job_id: JobId
    total_actions_applied: ActionCount
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_COMPLETED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            data={
                "job_id": self.job_id.value,
                "actions": self.total_actions_applied.value,
                "duration_ms": self.duration.value,
            },
            job_id=self.job_id.value,
        )


# ── Animation Failed Event ──


@dataclass(frozen=True)
class AnimationFailedEvent:
    """Public event: Animation phase failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    failed_layer_id: Optional[LayerId] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, object] = {
            "job_id": self.job_id.value,
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.failed_layer_id:
            data["failed_layer_id"] = self.failed_layer_id.value
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_FAILED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=self.job_id.value,
        )


__all__ = [
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
]
