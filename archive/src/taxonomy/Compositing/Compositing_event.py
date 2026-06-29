"""Goal: Compositing pipeline events — frame assembly, blend, overlay."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from src.taxonomy.Base.Base_vo import LayerId
from src.taxonomy.Document.Document_vo import Timestamp
from src.taxonomy.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    CompositingEventName,
    JobId,
    DurationMs,
    LayerCount,
    BlendCount,
    ErrorCode,
    ErrorMessage,
    Coordinate2D,
    Dimensions2D,
    FrameIndex,
    BlendModeName,
    CursorStyleName,
)
from src.taxonomy.Animation.Animation_vo import FrameNumber, FrameCount


@dataclass(frozen=True)
class CompositingStartedEvent:
    """Public event: Compositing phase started."""

    job_id: JobId
    frame_count: FrameIndex
    blend_mode_count: FrameIndex
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.COMPOSITING_STARTED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "frames": self.frame_count.value,
                "blend_modes": self.blend_mode_count.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class FrameCompositedEvent:
    """Public event: Single frame composited and ready for encoding."""

    job_id: JobId
    frame_number: FrameNumber
    layer_count: LayerCount
    blend_count: BlendCount
    dimensions: Dimensions2D
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.FRAME_COMPOSITED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "frame": self.frame_number.frame,
                "layers": self.layer_count.count,
                "blends": self.blend_count.count,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class BlendModeAppliedEvent:
    """Public event: Blend mode applied during compositing."""

    job_id: JobId
    frame_number: FrameNumber
    layer_id: LayerId
    blend_mode: BlendModeName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.BLEND_MODE_APPLIED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "frame": self.frame_number.frame,
                "layer_id": str(self.layer_id),
                "blend_mode": self.blend_mode.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class CursorOverlayAddedEvent:
    """Public event: Cursor overlay composited onto frame."""

    job_id: JobId
    frame_number: FrameNumber
    cursor_pos: Coordinate2D
    cursor_style: CursorStyleName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.CURSOR_OVERLAY_ADDED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "frame": self.frame_number.frame,
                "cursor": {"x": self.cursor_pos.x, "y": self.cursor_pos.y},
                "style": self.cursor_style.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class CompositingCompletedEvent:
    """Public event: All frames composited successfully."""

    job_id: JobId
    total_frames: FrameCount
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CompositingEventName.COMPOSITING_COMPLETED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "frames": self.total_frames.count,
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class CompositingFailedEvent:
    """Public event: Compositing phase failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    failed_frame: Optional[int] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, Any] = {
            "job_id": str(self.job_id),
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.failed_frame is not None:
            data["failed_frame"] = self.failed_frame
        return EventPayload.create(
            event_type=CompositingEventName.COMPOSITING_FAILED,
            category=EventCategory.COMPOSITING,
            source=EventSource.COMPOSITOR_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=str(self.job_id),
        )


__all__ = [
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
]
