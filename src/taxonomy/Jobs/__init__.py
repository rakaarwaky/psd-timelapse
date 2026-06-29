"""Goal: Jobs domain exports."""

from __future__ import annotations

from .Jobs_api import (
    ApiErrorCode,
    SortOrder,
    PaginationParams,
    PaginatedResponse,
    JobCreateRequest,
    JobResponse,
    WebSocketEventType,
    WebSocketMessage,
)
from .Jobs_error import (
    JobErrorCategory,
    JobNotFoundError,
    JobCancelledError,
    InvalidJobStateError,
    DuplicateJobError,
    JobQueueFullError,
)
from .Lifecycle_event import (
    JobSubmittedEvent,
    JobStartedEvent,
    JobCompletedEvent,
    JobFailedEvent,
    JobCancelledEvent,
)

__all__ = [
    # API
    "ApiErrorCode",
    "SortOrder",
    "PaginationParams",
    "PaginatedResponse",
    "JobCreateRequest",
    "JobResponse",
    "WebSocketEventType",
    "WebSocketMessage",
    # Errors
    "JobErrorCategory",
    "JobNotFoundError",
    "JobCancelledError",
    "InvalidJobStateError",
    "DuplicateJobError",
    "JobQueueFullError",
    # Lifecycle events
    "JobSubmittedEvent",
    "JobStartedEvent",
    "JobCompletedEvent",
    "JobFailedEvent",
    "JobCancelledEvent",
]
