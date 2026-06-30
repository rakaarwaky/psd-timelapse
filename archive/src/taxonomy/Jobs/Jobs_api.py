"""Goal: API request/response types and WebSocket message value objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum


# ── API Error Code ──


class ApiErrorCode(Enum):
    """Standardized API error codes."""

    INVALID_REQUEST = "invalid_request"
    FILE_TOO_LARGE = "file_too_large"
    UNSUPPORTED_FORMAT = "unsupported_format"
    PSD_PARSE_FAILED = "psd_parse_failed"
    JOB_NOT_FOUND = "job_not_found"
    JOB_CANCELLED = "job_cancelled"
    RENDER_FAILED = "render_failed"
    INTERNAL_ERROR = "internal_error"
    RATE_LIMITED = "rate_limited"
    UNAUTHORIZED = "unauthorized"

    @property
    def http_status(self) -> int:
        status_map = {
            ApiErrorCode.INVALID_REQUEST: 400,
            ApiErrorCode.FILE_TOO_LARGE: 413,
            ApiErrorCode.UNSUPPORTED_FORMAT: 415,
            ApiErrorCode.PSD_PARSE_FAILED: 422,
            ApiErrorCode.JOB_NOT_FOUND: 404,
            ApiErrorCode.JOB_CANCELLED: 409,
            ApiErrorCode.RENDER_FAILED: 500,
            ApiErrorCode.INTERNAL_ERROR: 500,
            ApiErrorCode.RATE_LIMITED: 429,
            ApiErrorCode.UNAUTHORIZED: 401,
        }
        return status_map.get(self, 500)


# ── Sort Order ──


class SortOrder(Enum):
    """Sort order for list endpoints."""

    ASCENDING = "asc"
    DESCENDING = "desc"

    @property
    def is_descending(self) -> bool:
        return self == SortOrder.DESCENDING


# ── Pagination ──


@dataclass(frozen=True)
class PaginationParams:
    """Pagination parameters for list endpoints."""

    page: int = 1
    per_page: int = 20
    sort_by: str = "created_at"
    sort_order: SortOrder = SortOrder.DESCENDING

    def __post_init__(self):
        object.__setattr__(self, "page", max(1, self.page))
        object.__setattr__(self, "per_page", max(1, min(100, self.per_page)))

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.per_page

    @property
    def limit(self) -> int:
        return self.per_page


# ── Paginated Response ──


@dataclass(frozen=True)
class PaginatedResponse:
    """Paginated response wrapper."""

    items: List[Dict[str, Any]]
    total: int
    page: int
    per_page: int

    @property
    def total_pages(self) -> int:
        return (
            (self.total + self.per_page - 1) // self.per_page
            if self.per_page > 0
            else 0
        )

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1


# ── Job Create Request ──


@dataclass(frozen=True)
class JobCreateRequest:
    """Request body for creating a new job."""

    filename: str
    file_size_bytes: int
    output_width: int = 1920
    output_height: int = 1080
    frame_rate: int = 30
    codec: str = "h264"
    quality: str = "high"
    temperament: str = "methodical"
    enable_camera: bool = True
    enable_cursor: bool = False
    enable_annotations: bool = False
    metadata: Optional[Dict[str, str]] = None

    def __post_init__(self):
        if not self.filename.endswith(".psd"):
            raise ValueError("File must be a PSD file")
        if self.output_width <= 0 or self.output_height <= 0:
            raise ValueError("Output dimensions must be positive")


# ── Job Response ──


@dataclass(frozen=True)
class JobResponse:
    """Response body for a single job."""

    job_id: str
    status: str
    stage: str
    progress: float
    filename: str
    created_at: str
    output_url: Optional[str] = None
    error_message: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None

    @property
    def is_complete(self) -> bool:
        return self.status == "complete"

    @property
    def is_downloadable(self) -> bool:
        return self.is_complete and self.output_url is not None


# ── WebSocket Event Type ──


class WebSocketEventType(Enum):
    """Types of WebSocket events for job progress."""

    JOB_STARTED = "job_started"
    PROGRESS = "progress"
    PHASE_CHANGE = "phase_change"
    JOB_COMPLETED = "job_completed"
    JOB_FAILED = "job_failed"
    JOB_CANCELLED = "job_cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in (
            WebSocketEventType.JOB_COMPLETED,
            WebSocketEventType.JOB_FAILED,
            WebSocketEventType.JOB_CANCELLED,
        )


# ── WebSocket Message ──


@dataclass(frozen=True)
class WebSocketMessage:
    """WebSocket message for real-time job progress."""

    event_type: WebSocketEventType
    job_id: str
    timestamp: str
    data: Dict[str, Any] = field(default_factory=dict)

    @property
    def event(self) -> str:
        return self.event_type.value

    def to_json(self) -> Dict[str, Any]:
        return {
            "event": self.event,
            "job_id": self.job_id,
            "timestamp": self.timestamp,
            "data": self.data,
        }

    @staticmethod
    def progress(
        job_id: str, stage: str, progress: float, frame: int, total: int
    ) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.PROGRESS,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"stage": stage, "progress": progress, "frame": frame, "total": total},
        )

    @staticmethod
    def phase_change(job_id: str, old_stage: str, new_stage: str) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.PHASE_CHANGE,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"from": old_stage, "to": new_stage},
        )

    @staticmethod
    def completed(
        job_id: str, output_url: str, duration_seconds: float
    ) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.JOB_COMPLETED,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"output_url": output_url, "duration_seconds": duration_seconds},
        )

    @staticmethod
    def failed(job_id: str, error: str) -> "WebSocketMessage":
        return WebSocketMessage(
            event_type=WebSocketEventType.JOB_FAILED,
            job_id=job_id,
            timestamp=datetime.now().isoformat(),
            data={"error": error},
        )


__all__ = [
    "ApiErrorCode",
    "SortOrder",
    "PaginationParams",
    "PaginatedResponse",
    "JobCreateRequest",
    "JobResponse",
    "WebSocketEventType",
    "WebSocketMessage",
]
