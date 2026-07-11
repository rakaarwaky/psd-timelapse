# PURPOSE: System-level configuration and manifest value objects

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from .taxonomy_system_constant import (
    JOB_PRIORITY_LOW,
    JOB_PRIORITY_NORMAL,
    JOB_PRIORITY_HIGH,
    JOB_PRIORITY_CRITICAL,
)


# ── Job Priority ──


class JobPriority(Enum):
    """Numeric priority for queued jobs.

    Mirrors the ``JOB_PRIORITY_*`` constants in
    ``taxonomy_system_constant.py`` so callers can use either the
    integer constants or the enum.
    """

    LOW = JOB_PRIORITY_LOW
    NORMAL = JOB_PRIORITY_NORMAL
    HIGH = JOB_PRIORITY_HIGH
    CRITICAL = JOB_PRIORITY_CRITICAL


# ── System Config ──


@dataclass(frozen=True)
class SystemConfig:
    """Complete system configuration combining all sub-configs."""

    video: object = None  # VideoOutputConfig — lazy to avoid circular
    parsing: object = None  # PSDParseConfig
    rendering: object = None  # RenderConfig
    custom_metadata: Dict[str, str] = field(default_factory=dict)


# ── Pipeline Stage ──


class PipelineStage(Enum):
    """Stages in the capability pipeline."""

    PENDING = "pending"
    PARSING = "parsing"
    SCRIPTING = "scripting"
    ANIMATING = "animating"
    COMPOSITING = "compositing"
    RENDERING = "rendering"
    ENCODING = "encoding"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_terminal(self) -> bool:
        return self in (
            PipelineStage.COMPLETE,
            PipelineStage.FAILED,
            PipelineStage.CANCELLED,
        )

    @property
    def is_active(self) -> bool:
        return self not in (PipelineStage.PENDING,) and not self.is_terminal

    @property
    def display_name(self) -> str:
        return self.value.capitalize()


# ── Job Status ──


@dataclass(frozen=True)
class JobStatus:
    """Current status of a processing job."""

    stage: PipelineStage = PipelineStage.PENDING
    progress: float = 0.0
    current_frame: int = 0
    total_frames: int = 0
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3

    def __post_init__(self):
        object.__setattr__(self, "progress", max(0.0, min(1.0, self.progress)))

    @property
    def is_complete(self) -> bool:
        return self.stage == PipelineStage.COMPLETE

    @property
    def is_failed(self) -> bool:
        return self.stage == PipelineStage.FAILED

    @property
    def is_cancelled(self) -> bool:
        return self.stage == PipelineStage.CANCELLED

    @property
    def is_terminal(self) -> bool:
        return self.stage.is_terminal

    @property
    def remaining_frames(self) -> int:
        return max(0, self.total_frames - self.current_frame)

    @property
    def can_retry(self) -> bool:
        return self.retry_count < self.max_retries

    def advance(self, stage: PipelineStage, frame: int = 0) -> "JobStatus":
        progress = frame / self.total_frames if self.total_frames > 0 else 0.0
        return JobStatus(
            stage=stage,
            progress=progress,
            current_frame=frame,
            total_frames=self.total_frames,
            retry_count=self.retry_count,
            max_retries=self.max_retries,
        )


# ── Job Metadata ──


@dataclass(frozen=True)
class JobMetadata:
    """Metadata about a processing job."""

    original_filename: str = ""
    file_size_bytes: int = 0
    layer_count: int = 0
    psd_width: int = 0
    psd_height: int = 0
    color_mode: str = "RGB"
    tags: List[str] = field(default_factory=list)
    custom_fields: Dict[str, str] = field(default_factory=dict)

    @property
    def is_valid_psd(self) -> bool:
        return self.psd_width > 0 and self.psd_height > 0 and self.layer_count > 0


# ── Pipeline Metrics ──


@dataclass(frozen=True)
class PipelineMetrics:
    """Performance metrics for pipeline execution."""

    parsing_duration_ms: float = 0.0
    scripting_duration_ms: float = 0.0
    animating_duration_ms: float = 0.0
    compositing_duration_ms: float = 0.0
    rendering_duration_ms: float = 0.0
    encoding_duration_ms: float = 0.0
    total_duration_ms: float = 0.0
    frames_rendered: int = 0
    frames_encoded: int = 0
    peak_memory_mb: float = 0.0
    errors: List[str] = field(default_factory=list)

    @property
    def total_duration_seconds(self) -> float:
        return self.total_duration_ms / 1000.0

    @property
    def render_fps(self) -> float:
        if self.rendering_duration_ms <= 0:
            return 0.0
        return self.frames_rendered / (self.rendering_duration_ms / 1000.0)

    @property
    def bottleneck_stage(self) -> str:
        stages = {
            "parsing": self.parsing_duration_ms,
            "scripting": self.scripting_duration_ms,
            "animating": self.animating_duration_ms,
            "compositing": self.compositing_duration_ms,
            "rendering": self.rendering_duration_ms,
            "encoding": self.encoding_duration_ms,
        }
        return max(stages, key=lambda k: stages[k]) if stages else "unknown"


# ── Job Manifest ──


@dataclass(frozen=True)
class JobManifest:
    """Complete job manifest for tracking a PSD → MP4 pipeline execution."""

    job_id: str
    source_path: str
    output_path: Optional[str] = None
    status: JobStatus = field(default_factory=JobStatus)
    metadata: JobMetadata = field(default_factory=JobMetadata)
    metrics: PipelineMetrics = field(default_factory=PipelineMetrics)
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_details: Optional[str] = None

    @property
    def is_active(self) -> bool:
        return self.status.stage.is_active

    @property
    def is_terminal(self) -> bool:
        return self.status.stage.is_terminal

    @property
    def processing_time_seconds(self) -> float:
        if not self.started_at:
            return 0.0
        end = self.completed_at or datetime.now()
        return (end - self.started_at).total_seconds()

    def to_dict(self) -> Dict[str, object]:
        return {
            "job_id": self.job_id,
            "source": self.source_path,
            "output": self.output_path,
            "stage": self.status.stage.value,
            "progress": self.status.progress,
            "created": self.created_at.isoformat() if self.created_at else None,
            "error": self.error_details,
        }


__all__ = [
    "SystemConfig",
    "PipelineStage",
    "JobPriority",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
]
