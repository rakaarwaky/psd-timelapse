"""Capability seam protocol for the Renderer feature.

AES402 moves every per-stage verb off the single-entry-point
``RendererAggregate.execute`` and onto this named protocol, so the
concrete orchestrator can keep its dispatch arm delegating to one
interface instead of one method per verb.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from pathlib import Path

from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PsdToMp4Config,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.taxonomy_renderer_vo import RenderResultVO


class RendererCapabilitySeamProtocol(ABC):
    """Per-stage verbs the Renderer aggregate dispatches onto."""

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        ...

    @abstractmethod
    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for rasterization and encoding events."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Request cancellation at the next safe sequential frame boundary."""
        ...

    @abstractmethod
    def render_video(
        self,
        frames: Iterator[SceneFrame],
        total_frames: int,
        fps: float,
        output_path: Path,
        config: PsdToMp4Config | None = None,
        progress_callback: Callable[[PipelineProgress], None] | None = None,
    ) -> RenderResultVO:
        """Rasterize the scene stream and encode one sequential MP4 output."""
        ...


__all__ = ["RendererCapabilitySeamProtocol"]
