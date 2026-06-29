"""Goal: Job lifecycle errors — job not found, cancelled, invalid state."""

from __future__ import annotations

from dataclasses import dataclass, field

# Cross-domain imports
from src.domain.Base.Base_event_types import (
    ErrorCategory,
    ErrorMessage,
    ErrorContext,
    JobId,
    ReasonValue,
)
from src.taxonomy._01_value_objects.Core_Primitives import Uuid
from src.domain.Base.Base_error import RecoverableError, FatalError


# ── Job Error Category ──


class JobErrorCategory:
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
    def create(job_id: JobId, reason: str) -> "JobCancelledError":
        return JobCancelledError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.JOB_CANCELLED),
            message=ErrorMessage(f"Job cancelled: {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "reason": reason,
                }
            ),
            job_id=job_id,
            reason=ReasonValue(reason),
        )


# ── Invalid State Error ──


@dataclass(frozen=True)
class InvalidJobStateError(RecoverableError):
    """Job is in an invalid state for the requested operation."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    current_state: str = ""
    expected_state: str = ""

    @staticmethod
    def create(
        job_id: JobId, current_state: str, expected_state: str
    ) -> "InvalidJobStateError":
        return InvalidJobStateError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.INVALID_STATE),
            message=ErrorMessage(
                f"Job {job_id.value} is in state '{current_state}', expected '{expected_state}'"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "current_state": current_state,
                    "expected_state": expected_state,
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
    filename: str = ""

    @staticmethod
    def create(job_id: JobId, filename: str) -> "DuplicateJobError":
        return DuplicateJobError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.DUPLICATE_JOB),
            message=ErrorMessage(f"Duplicate job for file: {filename}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "filename": filename,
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

    current_queue_size: int = 0
    max_queue_size: int = 0

    @staticmethod
    def create(current_queue_size: int, max_queue_size: int) -> "JobQueueFullError":
        return JobQueueFullError(
            error_id=Uuid(),
            category=ErrorCategory(JobErrorCategory.QUEUE_FULL),
            message=ErrorMessage(
                f"Job queue full: {current_queue_size}/{max_queue_size}"
            ),
            context=ErrorContext(
                data={
                    "current_queue_size": current_queue_size,
                    "max_queue_size": max_queue_size,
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
