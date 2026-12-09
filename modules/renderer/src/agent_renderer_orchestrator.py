"""Dependency-aware agent driving rasterization and encoding for one video.

The agent owns only the aggregate surface (AES402 single ``execute`` entry
point). Per-stage verbs live on the injected ``RendererCapability`` which
implements ``IRendererProtocol``.
"""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import cast

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.renderer.src.contract_frame_rasterizer_protocol import (
    IFrameRasterizerProtocol,
)
from modules.renderer.src.contract_render_context_protocol import (
    IRenderContextProtocol,
)
from modules.renderer.src.contract_renderer_aggregate import (
    RendererAggregate,
)
from modules.renderer.src.contract_renderer_protocol import (
    IRendererProtocol,
)
from modules.renderer.src.contract_surface_manager_protocol import (
    ISurfaceManagerProtocol,
)
from modules.renderer.src.contract_video_encoder_protocol import (
    IVideoEncoderProtocol,
)
from modules.renderer.src.taxonomy_renderer_error import (
    RendererError,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    RendererOperationVO,
    RendererRequestVO,
    RendererResponseVO,
    RenderResultVO,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PsdToMp4Config,
)


class RendererOrchestrator(RendererAggregate):
    """Rasterize a scene stream and encode one sequential MP4 output.

    AES405-11: injects 4 protocol subsystems:
    - IRenderContextProtocol (compute context lifecycle)
    - ISurfaceManagerProtocol (surface cache)
    - IFrameRasterizerProtocol (frame rasterization)
    - IVideoEncoderProtocol (FFmpeg encoding)
    """

    # ─── Block 1: Module Declaration ──────────────
    def __init__(
        self,
        capability: IRendererProtocol,
        render_context: IRenderContextProtocol,
        surface_manager: ISurfaceManagerProtocol,
        frame_rasterizer: IFrameRasterizerProtocol,
        video_encoder: IVideoEncoderProtocol,
    ) -> None:
        self._capability = capability
        self._render_context = render_context
        self._surface_manager = surface_manager
        self._frame_rasterizer = frame_rasterizer
        self._video_encoder = video_encoder

    # ─── Block 2: Module Contract ─────────────
    def execute(
        self,
        request: RendererRequestVO,
    ) -> RendererResponseVO:
        """Run one requested Renderer verb and return its response envelope."""
        cap = self._capability
        op = request.operation
        if op is RendererOperationVO.RENDER_VIDEO:
            if request.frames is None or request.output_path is None:
                raise RendererError(
                    "RENDER_VIDEO requires frames and output_path on the request"
                )
            result = cap.render_video(
                frames=cast(Iterator[SceneFrame], request.frames),
                total_frames=request.total_frames,
                fps=request.fps,
                output_path=request.output_path,
                config=cast("PsdToMp4Config | None", request.config),
                progress_callback=cast(
                    "Callable[[PipelineProgress], None] | None",
                    request.progress_callback,
                ),
            )
            return RendererResponseVO(
                operation=op,
                result=result,
                active=cap.active,
            )
        if op is RendererOperationVO.SET_PROGRESS_CALLBACK:
            if request.progress_callback is not None:
                cap.set_progress_callback(
                    cast(
                        "Callable[[PipelineProgress], None]", request.progress_callback
                    )
                )
            return RendererResponseVO(operation=op, active=cap.active)
        if op is RendererOperationVO.CANCEL:
            cap.cancel()
            return RendererResponseVO(operation=op, active=cap.active)
        if op is RendererOperationVO.GET_ACTIVE:
            return RendererResponseVO(operation=op, active=cap.active)
        raise RendererError(f"Unknown Renderer operation: {op}")

    # ─── Delegated protocol verbs ─────────────
    @property
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        return self._capability.active

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for rasterization and encoding events."""
        self._capability.set_progress_callback(callback)

    def cancel(self) -> None:
        """Request cancellation at the next safe sequential frame boundary."""
        self._capability.cancel()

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
        return self._capability.render_video(
            frames=frames,
            total_frames=total_frames,
            fps=fps,
            output_path=output_path,
            config=config,
            progress_callback=progress_callback,
        )

    # ─── Block 3: Module Helpers ─────────
    def __repr__(self) -> str:
        return f"RendererOrchestrator(active={self._capability.active})"


__all__ = ["RendererOrchestrator"]
