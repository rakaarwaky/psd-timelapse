"""
Module: render_job_tracker.py

Tujuan:
    Render job → Lifecycle state machine (QUEUED→VALIDATING→PROCESSING→ENCODING→COMPLETE/FAILED)

Masalah:
    Render jobs have complex lifecycle with valid/invalid transitions, progress tracking, and resource limits

Solusi:
    State machine with transition validation, progress tracking, time/memory policy enforcement, and lifecycle event emission
"""

from __future__ import annotations

from src.core._02_capabilities._05_system.system_protocol import (
    JOB_STATE_TRANSITIONS,
)

import time
from typing import Dict, List

from ..system_protocol import (
    STATUS_ERROR,
    STATUS_OK,
    ByteSize,
    CleanupPolicy,
    DomainEvent,
    EngineProgress,
    EventName,
    EventPayload,
    JobState,
    PipelineStatistics,
    PolicyResourceCap,
    RenderJob,
    RenderJobCompletedEvent,
    RenderJobFailedEvent,
    RenderProgressEvent,
    TimeLimitPolicy,
    Uuid,
    ValidationReport,
)

# Valid state transitions (taxonomy-sourced)
_TRANSITIONS: Dict[JobState, List[JobState]] = JOB_STATE_TRANSITIONS


def create_job(psd_path: str, total_frames: int) -> RenderJob:
    """
    Create a new render job for a PSD file.

    Args:
        psd_path: Path to the PSD file.
        total_frames: Expected total frame count.

    Returns:
        A new RenderJob in QUEUED state.
    """
    job_id = str(Uuid())
    return RenderJob(
        job_id=job_id,
        psd_path=psd_path,
        total_frames=total_frames,
    )


def transition_job(
    job: RenderJob,
    new_state: JobState,
) -> bool:
    """
    Transition a job to a new state, enforcing valid transitions.

    Returns True if transition succeeded, False if invalid.
    """
    allowed = _TRANSITIONS.get(job.state, [])
    if new_state not in allowed:
        return False

    old_state = job.state
    job.state = new_state

    # Record lifecycle timestamps
    if new_state == JobState.PROCESSING:
        job.start_time = time.time()
    elif new_state in (JobState.COMPLETE, JobState.FAILED, JobState.CANCELLED):
        if job.start_time > 0:
            job.elapsed_seconds = time.time() - job.start_time

    # Emit domain event
    event = DomainEvent(
        name=EventName(f"render.{new_state.value}"),
        payload=EventPayload(
            {
                "job_id": job.job_id,
                "from": old_state.value,
                "to": new_state.value,
            }
        ),
    )
    job.events.append(event)

    return True


def update_progress(
    job: RenderJob,
    frames_rendered: int,
) -> RenderProgressEvent:
    """
    Update render progress and emit a progress event.

    Args:
        job: The active render job.
        frames_rendered: Current frame count.

    Returns:
        RenderProgressEvent with the current state.
    """
    job.frames_rendered = min(frames_rendered, job.total_frames)
    if job.start_time > 0:
        job.elapsed_seconds = time.time() - job.start_time

    return RenderProgressEvent(
        frame=job.frames_rendered,
        total=job.total_frames,
    )


def check_policies(
    job: RenderJob,
    memory_bytes: int = 0,
    max_time_seconds: float = 3600,
    max_memory_bytes: int = 4 * 1024 * 1024 * 1024,
) -> ValidationReport:
    """
    Check if a running job violates any resource policies.

    Args:
        job: The render job to check.
        memory_bytes: Current memory usage in bytes.
        max_time_seconds: Maximum allowed time.
        max_memory_bytes: Maximum allowed memory.

    Returns:
        ValidationReport with any violations.
    """
    issues = []

    # Time policy
    time_policy = TimeLimitPolicy(max_seconds=max_time_seconds)
    if job.elapsed_seconds > time_policy.max_seconds:
        issues.append(
            f"Time limit exceeded: {job.elapsed_seconds:.0f}s > {time_policy.max_seconds}s"
        )

    # Memory policy
    mem_limit = ByteSize(bytes=max_memory_bytes)
    resource_cap = PolicyResourceCap(max_memory_mb=max_memory_bytes / (1024 * 1024))
    current_mem = ByteSize(bytes=memory_bytes)
    if current_mem.bytes > mem_limit.bytes:
        issues.append(f"Memory limit exceeded: {current_mem.bytes} > {mem_limit.bytes}")

    # Cleanup policy check
    cleanup = CleanupPolicy(auto_clean=True)

    status = STATUS_ERROR if issues else STATUS_OK
    return ValidationReport(status=status, issues=issues)


def complete_job(job: RenderJob) -> RenderJobCompletedEvent:
    """Mark a job as complete and return completion event."""
    transition_job(job, JobState.COMPLETE)
    job.frames_rendered = job.total_frames
    return RenderJobCompletedEvent(job_id=job.job_id)


def fail_job(job: RenderJob, error: str) -> RenderJobFailedEvent:
    """Mark a job as failed with an error message."""
    job.error_message = error
    transition_job(job, JobState.FAILED)
    return RenderJobFailedEvent(job_id=job.job_id, error=error)


def get_job_statistics(job: RenderJob) -> PipelineStatistics:
    """Get pipeline statistics for the current job."""
    return PipelineStatistics(
        frames_rendered=job.frames_rendered,
        total_frames=job.total_frames,
        elapsed_seconds=job.elapsed_seconds,
    )


def get_job_progress(job: RenderJob) -> EngineProgress:
    """Get engine progress for the current job."""
    return EngineProgress(
        percent=job.progress_percent(),
        stage=job.state.value,
    )
