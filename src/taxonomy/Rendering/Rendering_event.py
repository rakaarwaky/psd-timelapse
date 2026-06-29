"""Goal: Rendering pipeline events — FFmpeg encoding, output generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

# Cross-domain imports
from src.domain.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    RenderingEventName,
    JobId,
    DurationSeconds,
    FileSize,
    ProgressPercent,
    ErrorCode,
    ErrorMessage,
    FFmpegStderr,
    Codec,
    QualityPresetName,
    FrameCount,
    OutputPath,
    Dimensions2D,
    Fps,
)
from src.taxonomy._01_value_objects.Core_Primitives import Timestamp
from src.domain.Animation.Animation_vo import FrameNumber


# ── Encoding Started Event ──


@dataclass(frozen=True)
class EncodingStartedEvent:
    """Public event: Video encoding started."""

    job_id: JobId
    codec: Codec
    quality: QualityPresetName
    dimensions: Dimensions2D
    frame_rate: Fps
    total_frames: FrameCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_STARTED,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "codec": self.codec.value,
                "quality": self.quality.value,
                "dimensions": {"w": self.dimensions.width, "h": self.dimensions.height},
                "frame_rate": self.frame_rate.value,
                "total_frames": self.total_frames.count,
            },
            job_id=str(self.job_id),
        )


# ── Encoding Progress Event ──


@dataclass(frozen=True)
class EncodingProgressEvent:
    """Public event: Video encoding progress update."""

    job_id: JobId
    frames_encoded: FrameNumber
    total_frames: FrameCount
    progress: ProgressPercent
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_PROGRESS,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "encoded": self.frames_encoded.frame,
                "total": self.total_frames.count,
                "progress": self.progress.value,
            },
            job_id=str(self.job_id),
        )


# ── Encoding Completed Event ──


@dataclass(frozen=True)
class EncodingCompletedEvent:
    """Public event: Video encoding completed successfully."""

    job_id: JobId
    output_path: OutputPath
    file_size: FileSize
    duration: DurationSeconds
    codec: Codec
    total_frames: FrameCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_COMPLETED,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "output_path": str(self.output_path),
                "file_size": self.file_size.value,
                "duration_seconds": self.duration.value,
                "codec": self.codec.value,
                "frames": self.total_frames.count,
            },
            job_id=str(self.job_id),
        )


# ── Encoding Failed Event ──


@dataclass(frozen=True)
class EncodingFailedEvent:
    """Public event: Video encoding failed."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    ffmpeg_stderr: Optional[FFmpegStderr] = None
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        data: Dict[str, Any] = {
            "job_id": str(self.job_id),
            "error_code": self.error_code.value,
            "error_message": self.error_message.value,
        }
        if self.ffmpeg_stderr:
            data["ffmpeg_stderr"] = self.ffmpeg_stderr.value
        return EventPayload.create(
            event_type=RenderingEventName.ENCODING_FAILED,
            category=EventCategory.RENDERING,
            source=EventSource.RENDERING_CAPABILITY,
            severity=EventSeverity.ERROR,
            data=data,
            job_id=str(self.job_id),
        )


__all__ = [
    "EncodingStartedEvent",
    "EncodingProgressEvent",
    "EncodingCompletedEvent",
    "EncodingFailedEvent",
]
