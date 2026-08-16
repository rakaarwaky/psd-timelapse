"""Domain state and progress values for one sequential PSD-to-MP4 render."""

from dataclasses import dataclass
from enum import StrEnum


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
