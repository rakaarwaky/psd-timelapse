# PURPOSE: Job-related error types

from dataclasses import dataclass, field
from enum import StrEnum

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import Uuid
from ..common.taxonomy_base_event import (
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    Filename,
    JobId,
    JobState,
    QueueSize,
    ReasonValue,
)
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── Job Error Category ──


class JobErrorCategory(StrEnum):
    """Job lifecycle error category constants."""

    JOB_NOT_FOUND = "job.not_found"
    JOB_CANCELLED = "job.cancelled"
    INVALID_STATE = "job.invalid_state"
    DUPLICATE_JOB = "job.duplicate"
    QUEUE_FULL = "job.queue_full"


# ── Job Not Found Error ──


@dataclass(frozen=True)
class JobNotFoundError(FatalError):
    """Requested job does not exist."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId) -> "JobNotFoundError":
        return JobNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.JOB_NOT_FOUND),
            message=ErrorMessage(f"Job not found: {job_id.value}"),
            context=ErrorContext(data={"job_id": job_id.value}),
            job_id=job_id,
        )


# ── Job Cancelled Error ──


@dataclass(frozen=True)
class JobCancelledError(FatalError):
    """Job was cancelled and cannot be resumed."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    reason: ReasonValue = field(default_factory=lambda: ReasonValue(""))

    @staticmethod
    def create(job_id: JobId, reason: ReasonValue) -> "JobCancelledError":
        return JobCancelledError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.JOB_CANCELLED),
            message=ErrorMessage(f"Job cancelled: {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
            reason=reason,
        )


# ── Invalid State Error ──


@dataclass(frozen=True)
class InvalidJobStateError(RecoverableError):
    """Job is in an invalid state for the requested operation."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    current_state: JobState = field(default_factory=lambda: JobState(""))
    expected_state: JobState = field(default_factory=lambda: JobState(""))

    @staticmethod
    def create(
        job_id: JobId, current_state: JobState, expected_state: JobState
    ) -> "InvalidJobStateError":
        return InvalidJobStateError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.INVALID_STATE),
            message=ErrorMessage(
                f"Job {job_id.value} is in state '{current_state.value}', expected '{expected_state.value}'"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "current_state": current_state.value,
                    "expected_state": expected_state.value,
                }
            ),
            job_id=job_id,
            current_state=current_state,
            expected_state=expected_state,
        )


# ── Duplicate Job Error ──


@dataclass(frozen=True)
class DuplicateJobError(FatalError):
    """Job with same filename already exists."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    filename: Filename = field(default_factory=lambda: Filename(""))

    @staticmethod
    def create(job_id: JobId, filename: Filename) -> "DuplicateJobError":
        return DuplicateJobError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.DUPLICATE_JOB),
            message=ErrorMessage(f"Duplicate job for file: {filename.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "filename": filename.value,
                    "existing_job_id": job_id.value,
                }
            ),
            job_id=job_id,
            filename=filename,
        )


# ── Queue Full Error ──


@dataclass(frozen=True)
class JobQueueFullError(RecoverableError):
    """Job queue is full, cannot accept new jobs."""

    current_queue_size: QueueSize = field(default_factory=lambda: QueueSize(0))
    max_queue_size: QueueSize = field(default_factory=lambda: QueueSize(0))

    @staticmethod
    def create(current_queue_size: QueueSize, max_queue_size: QueueSize) -> "JobQueueFullError":
        return JobQueueFullError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.QUEUE_FULL),
            message=ErrorMessage(
                f"Job queue full: {current_queue_size.value}/{max_queue_size.value}"
            ),
            context=ErrorContext(
                data={
                    "current_queue_size": current_queue_size.value,
                    "max_queue_size": max_queue_size.value,
                }
            ),
            current_queue_size=current_queue_size,
            max_queue_size=max_queue_size,
        )


__all__ = [
    "JobErrorCategory",
    "JobNotFoundError",
    "JobCancelledError",
    "InvalidJobStateError",
    "DuplicateJobError",
    "JobQueueFullError",
]
