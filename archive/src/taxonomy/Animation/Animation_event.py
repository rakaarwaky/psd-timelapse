"""Goal: Animation pipeline events — brush strokes, drag, keyframe interpolation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

# Cross-domain imports
from src.domain.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    AnimationEventName,
    JobId,
    TimelineId,
    ActionCount,
    DurationMs,
    RevealStyle,
    EasingType,
    ErrorCode,
    ErrorMessage,
    Coordinate2D,
    StrokeCount,
    KeyframeCount,
)
from src.taxonomy._01_value_objects.Core_Primitives import Timestamp, LayerId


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
                "job_id": str(self.job_id),
                "timeline_id": str(self.timeline),
                "actions": self.total_actions.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "strokes": self.stroke_count,
                "duration_ms": self.duration.value,
                "reveal_style": self.reveal_style.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "start": {"x": self.start.x, "y": self.start.y},
                "end": {"x": self.end.x, "y": self.end.y},
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "layer_id": str(self.layer_id),
                "keyframes": self.keyframe_count,
                "easing": self.easing.value,
            },
            job_id=str(self.job_id),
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
                "job_id": str(self.job_id),
                "actions": self.total_actions_applied.value,
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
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
        data: Dict[str, Any] = {
            "job_id": str(self.job_id),
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.failed_layer_id:
            data["failed_layer_id"] = str(self.failed_layer_id)
        return EventPayload.create(
            event_type=AnimationEventName.ANIMATION_FAILED,
            category=EventCategory.ANIMATION,
            source=EventSource.ANIMATOR_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=str(self.job_id),
        )


__all__ = [
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
]
