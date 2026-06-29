"""Goal: System configuration and job manifest types — output specs, codec, rendering, job tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


# ═══════════════════════════════════════════════════════════════════════════════
# CONFIG SYSTEM
# ═══════════════════════════════════════════════════════════════════════════════

# ── Video Codec ──


class VideoCodec(Enum):
    """Supported video codecs for output."""

    H264 = "libx264"
    H265 = "libx265"
    VP9 = "libvpx-vp9"
    AV1 = "libaom-av1"

    @property
    def is_modern(self) -> bool:
        return self in (VideoCodec.H265, VideoCodec.AV1)

    @property
    def file_extension(self) -> str:
        return "mp4" if self in (VideoCodec.H264, VideoCodec.H265) else "webm"


# ── Pixel Format ──


class PixelFormat(Enum):
    """FFmpeg pixel formats for output."""

    YUV420P = "yuv420p"
    YUV422P = "yuv422p"
    YUV444P = "yuv444p"
    RGB24 = "rgb24"
    RGBA = "rgba"

    @property
    def is_chroma_subsampled(self) -> bool:
        return self in (PixelFormat.YUV420P, PixelFormat.YUV422P)


# ── Output Quality ──


class QualityPreset(Enum):
    """FFmpeg CRF quality presets."""

    LOSSLESS = 0
    HIGH = 18
    MEDIUM = 23
    LOW = 28

    @property
    def is_visually_lossless(self) -> bool:
        return self.value <= 20


# ── Video Output Config ──


@dataclass(frozen=True)
class VideoOutputConfig:
    """Complete video encoding configuration."""

    width: int = 1920
    height: int = 1080
    frame_rate: int = 30
    codec: VideoCodec = VideoCodec.H264
    quality: QualityPreset = QualityPreset.HIGH
    pixel_format: PixelFormat = PixelFormat.YUV420P
    audio_enabled: bool = False

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Output dimensions must be positive")
        if self.frame_rate <= 0:
            raise ValueError("Frame rate must be positive")

    @property
    def total_pixels(self) -> int:
        return self.width * self.height

    @property
    def is_hd(self) -> bool:
        return self.width >= 1280 and self.height >= 720

    @property
    def is_full_hd(self) -> bool:
        return self.width >= 1920 and self.height >= 1080

    @property
    def is_4k(self) -> bool:
        return self.width >= 3840 and self.height >= 2160

    @property
    def crf_value(self) -> int:
        return self.quality.value

    def to_ffmpeg_args(self) -> list[str]:
        return [
            "-c:v",
            self.codec.value,
            "-crf",
            str(self.crf_value),
            "-pix_fmt",
            self.pixel_format.value,
            "-r",
            str(self.frame_rate),
            "-s",
            f"{self.width}x{self.height}",
        ]


# ── PSD Parse Config ──


class LayerFilterMode(Enum):
    """How to filter PSD layers during parsing."""

    ALL = "all"
    VISIBLE_ONLY = "visible_only"
    TOP_LEVEL_ONLY = "top_level"
    EXCLUDE_GROUPS = "exclude_groups"


@dataclass(frozen=True)
class PSDParseConfig:
    """Configuration for PSD file parsing."""

    max_layer_depth: Optional[int] = None
    filter_mode: LayerFilterMode = LayerFilterMode.ALL
    include_hidden_layers: bool = False
    include_groups: bool = True
    include_adjustment_layers: bool = False
    include_mask_layers: bool = True
    max_file_size_mb: int = 500
    timeout_seconds: int = 300

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


# ── Render Config ──


class RenderBackend(Enum):
    """Rendering backend engine."""

    PILLOW = "pillow"
    NUMPY = "numpy"
    OPENCV = "opencv"


@dataclass(frozen=True)
class RenderConfig:
    """Configuration for the rendering pipeline."""

    backend: RenderBackend = RenderBackend.PILLOW
    antialiasing: bool = True
    motion_blur: bool = False
    motion_blur_samples: int = 8
    batch_size: int = 16
    max_workers: int = 4
    use_gpu: bool = False

    @property
    def is_parallel(self) -> bool:
        return self.max_workers > 1


# ── System Config ──


@dataclass(frozen=True)
class SystemConfig:
    """Complete system configuration combining all sub-configs."""

    video: VideoOutputConfig = field(default_factory=VideoOutputConfig)
    parsing: PSDParseConfig = field(default_factory=PSDParseConfig)
    rendering: RenderConfig = field(default_factory=RenderConfig)
    custom_metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def output_extension(self) -> str:
        return self.video.codec.file_extension

    @property
    def estimated_memory_mb(self) -> float:
        pixels = self.video.total_pixels * 4  # RGBA
        frame_mb = pixels / (1024 * 1024)
        return round(frame_mb * self.rendering.batch_size, 1)


# ═══════════════════════════════════════════════════════════════════════════════
# MANIFEST TYPES
# ═══════════════════════════════════════════════════════════════════════════════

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


# ── Job Priority ──


class JobPriority(Enum):
    """Job scheduling priority."""

    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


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

    def to_dict(self) -> Dict[str, Any]:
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
    # Config System
    "VideoCodec",
    "PixelFormat",
    "QualityPreset",
    "VideoOutputConfig",
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderBackend",
    "RenderConfig",
    "SystemConfig",
    # Manifest Types
    "PipelineStage",
    "JobPriority",
    "JobStatus",
    "JobMetadata",
    "PipelineMetrics",
    "JobManifest",
]
