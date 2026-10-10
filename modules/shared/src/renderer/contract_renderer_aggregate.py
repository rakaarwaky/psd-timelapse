"""Public aggregate contract for the Renderer pipeline."""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PsdToMp4Config,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.contract_frame_rasterizer_protocol import (
    IFrameIRasterizerProtocol,
)
from modules.shared.src.renderer.contract_render_context_protocol import (
    IRenderContextProtocol,
)
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    ISurfaceManagerProtocol,
)
from modules.shared.src.renderer.contract_video_encoder_protocol import (
    IVideoEncoderProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import RenderResultVO


@dataclass(frozen=True)
class RendererDependencies:
    """Wiring bundle of every collaborator one Renderer aggregate needs."""

    render_context: IRenderContextProtocol
    surface_manager: ISurfaceManagerProtocol
    frame_rasterizer: IFrameIRasterizerProtocol
    video_encoder: IVideoEncoderProtocol


class RendererAggregate(ABC):
    """Aggregate interface for one sequential rasterization and encoding run."""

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


__all__ = ["RendererAggregate", "RendererDependencies"]
