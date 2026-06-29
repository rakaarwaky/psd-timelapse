"""Goal: Progress tracking events — heartbeat, phase changes, frame updates."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.taxonomy.Document.Document_vo import Timestamp
from src.taxonomy.Base.Base_event_types import (
    EventPayload,
    EventCategory,
    EventSource,
    ProgressEventName,
    JobId,
    PhaseName,
    ProgressPercent,
    EtaSeconds,
    Fps,
    RemainingFrames,
    DurationMs,
)
from src.taxonomy.Animation.Animation_vo import FrameNumber, FrameCount


@dataclass(frozen=True)
class PhaseChangedEvent:
    """Public event: Pipeline phase transition."""

    job_id: JobId
    from_phase: PhaseName
    to_phase: PhaseName
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.PHASE_CHANGED,
            category=EventCategory.PROGRESS,
            source=EventSource.AGENT,
            data={
                "job_id": str(self.job_id),
                "from_phase": self.from_phase.value,
                "to_phase": self.to_phase.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class FrameCompletedEvent:
    """Public event: Single frame rendered and saved."""

    job_id: JobId
    frame_number: FrameNumber
    total_frames: FrameCount
    duration: DurationMs
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.FRAME_COMPLETED,
            category=EventCategory.PROGRESS,
            source=EventSource.COMPOSITOR_CAPABILITY,
            data={
                "job_id": str(self.job_id),
                "frame": self.frame_number.frame,
                "total": self.total_frames.count,
                "duration_ms": self.duration.value,
            },
            job_id=str(self.job_id),
        )

    @property
    def progress_percent(self) -> float:
        if self.total_frames.count == 0:
            return 100.0
        return (self.frame_number.frame / self.total_frames.count) * 100.0


@dataclass(frozen=True)
class ProgressUpdatedEvent:
    """Public event: Overall job progress update."""

    job_id: JobId
    phase: PhaseName
    progress: ProgressPercent
    current_frame: FrameNumber
    total_frames: FrameCount
    eta: EtaSeconds
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.PROGRESS_UPDATED,
            category=EventCategory.PROGRESS,
            source=EventSource.AGENT,
            data={
                "job_id": str(self.job_id),
                "phase": self.phase.value,
                "progress": self.progress.value,
                "frame": self.current_frame.frame,
                "total": self.total_frames.count,
                "eta": self.eta.value,
            },
            job_id=str(self.job_id),
        )


@dataclass(frozen=True)
class ETAUpdatedEvent:
    """Public event: Estimated time remaining update."""

    job_id: JobId
    eta: EtaSeconds
    fps: Fps
    remaining: RemainingFrames
    timestamp: Timestamp = field(default_factory=Timestamp.now)

    def to_payload(self) -> EventPayload:
        return EventPayload.create(
            event_type=ProgressEventName.ETA_UPDATED,
            category=EventCategory.PROGRESS,
            source=EventSource.AGENT,
            data={
                "job_id": str(self.job_id),
                "eta_seconds": self.eta.value,
                "fps": self.fps.value,
                "remaining": self.remaining.value,
            },
            job_id=str(self.job_id),
        )


__all__ = [
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
]
