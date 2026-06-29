"""Goal: Job lifecycle events — job submission, completion, failure, cancellation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from src.taxonomy.Document.Document_vo import Timestamp
from src.taxonomy.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    EventSeverity,
    LifecycleEventName,
    JobId,
    Filename,
    PhaseName,
    ErrorCode,
    ErrorMessage,
    OutputPath,
    DurationSeconds,
    FrameCount,
    Reason,
    FileSize,
)


@dataclass(frozen=True)
class JobSubmittedEvent:
    """Public event: PSD job submitted to processing queue."""

    job_id: JobId
    filename: Filename
    file_size: FileSize
    timestamp: Timestamp = field(default_factory=Timestamp.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_payload(self, correlation_id: Optional[str] = None) -> EventPayload:
        return EventPayload.create(
            event_type=LifecycleEventName.JOB_SUBMITTED,
            category=EventCategory.LIFECYCLE,
            source=EventSource.JOB_QUEUE,
            data={
                "job_id": str(self.job_id),
                "filename": self.filename.value,
                "file_size": self.file_size.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class JobStartedEvent:
    """Public event: Job processing has started."""

    job_id: JobId
    phase: PhaseName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self, correlation_id: Optional[str] = None) -> EventPayload:
        return EventPayload.create(
            event_type=LifecycleEventName.JOB_STARTED,
            category=EventCategory.LIFECYCLE,
            source=EventSource.AGENT,
            data={"job_id": str(self.job_id), "phase": self.phase.value},
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class JobCompletedEvent:
    """Public event: Job successfully completed."""

    job_id: JobId
    output_path: OutputPath
    duration: DurationSeconds
    total_frames: FrameCount
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self, correlation_id: Optional[str] = None) -> EventPayload:
        return EventPayload.create(
            event_type=LifecycleEventName.JOB_COMPLETED,
            category=EventCategory.LIFECYCLE,
            source=EventSource.RENDERING_CAPABILITY,
            severity=EventSeverity.INFO,
            data={
                "job_id": str(self.job_id),
                "output_path": str(self.output_path),
                "duration_seconds": self.duration.value,
                "total_frames": self.total_frames.count,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class JobFailedEvent:
    """Public event: Job failed during processing."""

    job_id: JobId
    error_code: ErrorCode
    error_message: ErrorMessage
    phase: PhaseName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self, correlation_id: Optional[str] = None) -> EventPayload:
        return EventPayload.create(
            event_type=LifecycleEventName.JOB_FAILED,
            category=EventCategory.LIFECYCLE,
            source=EventSource.SYSTEM,
            severity=EventSeverity.ERROR,
            data={
                "job_id": str(self.job_id),
                "error_code": self.error_code.value,
                "error_message": self.error_message.value,
                "phase": self.phase.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class JobCancelledEvent:
    """Public event: Job was cancelled by user or system."""

    job_id: JobId
    reason: Reason
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self, correlation_id: Optional[str] = None) -> EventPayload:
        return EventPayload.create(
            event_type=LifecycleEventName.JOB_CANCELLED,
            category=EventCategory.LIFECYCLE,
            source=EventSource.AGENT,
            data={"job_id": str(self.job_id), "reason": self.reason.value},
            job_id=str(self.job_id),
        )


__all__ = [
    "JobSubmittedEvent",
    "JobStartedEvent",
    "JobCompletedEvent",
    "JobFailedEvent",
    "JobCancelledEvent",
]
