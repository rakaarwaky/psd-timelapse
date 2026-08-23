"""Public aggregate contract for the Compositor pipeline."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from pathlib import Path

from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import PsdToMp4Result


class CompositorAggregate(ABC):
    """Aggregate interface for one sequential PSD-to-MP4 render."""

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        ...

    @property
    @abstractmethod
    def stage(self) -> PipelineStage:
        """Return the active pipeline stage."""
        ...

    @abstractmethod
    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for stage and frame events."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""
        ...

    @abstractmethod
    def render(
        self, psd_path: Path, output_path: Path, work_dir: Path
    ) -> PsdToMp4Result:
        """Execute one PSD video through the declared dependency stages."""
        ...


__all__ = ["CompositorAggregate"]
