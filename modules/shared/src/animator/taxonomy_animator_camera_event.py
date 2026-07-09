# PURPOSE: Camera-related domain events

from __future__ import annotations

from dataclasses import dataclass, field

from ..common.taxonomy_common_vo import (
    Timestamp,
    Uuid,
    FrameNumber,
    EasingType,
)
from ..common.taxonomy_base_event import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    CameraEventName,
    JobId,
    Coordinate2D,
    DurationMs,
    Dimensions2D,
    KeyframeCount,
    PathType,
    ErrorCode,
    ErrorMessage,
)
from .taxonomy_animator_camera_vo import (
    ViewportCoordinate,
    WorldCoordinate,
    PixelDimension,
    ZoomLevel,
)


# ── Camera Moved Event ──


@dataclass(frozen=True)
class CameraMovedEvent:
    """Public event: Camera position changed."""

    job_id: JobId
    frame_number: FrameNumber
    from_pos: Coordinate2D
    to_pos: Coordinate2D
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.CAMERA_MOVED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": str(self.job_id),
                "frame": self.frame_number,
                "from": {"x": self.from_pos.x, "y": self.from_pos.y},
                "to": {"x": self.to_pos.x, "y": self.to_pos.y},
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
        )


# ── Zoom Changed Event ──


@dataclass(frozen=True)
class ZoomChangedEvent:
    """Public event: Camera zoom level changed."""

    job_id: JobId
    frame_number: FrameNumber
    from_zoom: ZoomLevel
    to_zoom: ZoomLevel
    center: Coordinate2D
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.ZOOM_CHANGED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": str(self.job_id),
                "frame": self.frame_number,
                "from_zoom": self.from_zoom.value,
                "to_zoom": self.to_zoom.value,
                "center": {"x": self.center.x, "y": self.center.y},
            },
            job_id=str(self.job_id),
        )


# ── Viewport Updated Event ──


@dataclass(frozen=True)
class ViewportUpdatedEvent:
    """Public event: Viewport dimensions or transform updated."""

    job_id: JobId
    dimensions: Dimensions2D
    camera_pos: Coordinate2D
    zoom_level: ZoomLevel
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.VIEWPORT_UPDATED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": str(self.job_id),
                "viewport": {"w": self.dimensions.width, "h": self.dimensions.height},
                "camera": {"x": self.camera_pos.x, "y": self.camera_pos.y},
                "zoom": self.zoom_level.value,
            },
            job_id=str(self.job_id),
        )


# ── Camera Path Computed Event ──


@dataclass(frozen=True)
class CameraPathComputedEvent:
    """Public event: Camera animation path computed."""

    job_id: JobId
    keyframe_count: KeyframeCount
    path_type: PathType
    easing: EasingType
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.CAMERA_PATH_COMPUTED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            data={
                "job_id": str(self.job_id),
                "keyframes": self.keyframe_count,
                "path_type": self.path_type.value,
                "easing": self.easing.value,
            },
            job_id=str(self.job_id),
        )


# ── Camera Failed Event ──


@dataclass(frozen=True)
class CameraFailedEvent:
    """Public event: Camera operation failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=CameraEventName.CAMERA_FAILED,
            category=EventCategory.CAMERA,
            source=EventSource.CAMERA_ENTITY,
            severity=EventSeverity.ERROR,
            data={
                "job_id": str(self.job_id),
                "error_code": self.error_code.value,
                "error_message": self.error_message.value,
            },
            job_id=str(self.job_id),
        )


__all__ = [
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
]
