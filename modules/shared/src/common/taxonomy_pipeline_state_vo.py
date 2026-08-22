"""Domain state, config, and progress values for one sequential PSD-to-MP4 render."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class PipelineStage(StrEnum):
    """Ordered stages exposed by the local render controller."""

    IDLE = "idle"
    VALIDATING = "validating"
    PLANNING = "planning"
    ANIMATING = "animating"
    COMPOSITING = "compositing"
    ENCODING = "encoding"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class PipelineProgress:
    """Progress snapshot for dashboard and MCP consumers."""

    stage: PipelineStage
    current: int = 0
    total: int = 0
    message: str = ""

    @property
    def percent(self) -> float:
        """Return bounded progress percentage for the current stage."""
        if self.total <= 0:
            return 0.0
        return min(max(self.current / self.total * 100.0, 0.0), 100.0)


@dataclass(frozen=True)
class PsdToMp4Config:
    """Canonical P0 render settings."""

    width: int = 1080
    height: int = 1920
    crf: int = 18
    preset: str = "veryfast"
    codec: str = "libx264"


@dataclass(frozen=True)
class PsdToMp4Result:
    """Artifacts emitted by the end-to-end pipeline."""

    video_path: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path
    total_frames: int
    fps: float


__all__ = [
    "PipelineProgress",
    "PipelineStage",
    "PsdToMp4Config",
    "PsdToMp4Result",
]
