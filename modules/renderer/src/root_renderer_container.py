"""Composition root for the Renderer feature."""

from __future__ import annotations

import logging
import os
from collections.abc import Callable

from PIL import Image

from modules.renderer.src.agent_renderer_orchestrator import RendererOrchestrator
from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.renderer.src.capabilities_render_context import (
    CapabilitiesRenderContext,
)
from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.renderer.src.capabilities_video_encoder import CapabilitiesVideoEncoder
from modules.renderer.src.utility_software_rasterizer import (
    render_scene_software,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.contract_frame_rasterizer_protocol import (
    FrameRasterizerProtocol,
)
from modules.shared.src.renderer.contract_render_context_protocol import (
    RenderContextProtocol,
)
from modules.shared.src.renderer.contract_renderer_aggregate import (
    RendererAggregate,
    RendererDependencies,
)
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    SurfaceManagerProtocol,
)
from modules.shared.src.renderer.contract_video_encoder_protocol import (
    VideoEncoderProtocol,
)

_LOGGER = logging.getLogger(__name__)

_gpu_release: Callable[[], None] | None
_gpu_render_frame: Callable[[SceneFrame], Image.Image] | None

try:
    from modules.renderer.src.utility_gpu_rasterizer import (
        release as _gpu_release,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_frame as _gpu_render_frame,
    )
except (ImportError, AttributeError):
    # PyOpenGL raises ImportError when the package is absent and
    # AttributeError (None.platform.eglQueryString) when the native
    # libEGL/libGL shared objects are missing — both mean "no GPU path".
    _gpu_release = None
    _gpu_render_frame = None


def _select_raster_backend() -> tuple[
    Callable[[SceneFrame], Image.Image] | None,
    Callable[[], None] | None,
]:
    """Detect the raster backend once and return (render_fn, release_fn).

    Set PSD_RASTER_BACKEND=cpu to skip GPU probing entirely (required on
    CPU-only hosts such as CI runners, where Mesa's software EGL would
    otherwise "succeed" and make every frame pathologically slow).
    GPU rasterization is otherwise the default; when the EGL/PyOpenGL pipeline
    cannot be initialised (headless CI, missing EGL platform, no GPU device),
    degrade to the Pillow CPU software rasterizer so rendering still succeeds.
    """
    if os.environ.get("PSD_RASTER_BACKEND", "").strip().lower() == "cpu":
        _LOGGER.info("raster backend forced to CPU via PSD_RASTER_BACKEND")
        return render_scene_software, (lambda: None)

    if _gpu_render_frame is not None:
        try:
            from modules.renderer.src.utility_gpu_rasterizer import (
                init_pipeline,
            )

            if init_pipeline(320, 240):
                _LOGGER.info("raster backend: GPU (EGL/PyOpenGL)")
                return _gpu_render_frame, _gpu_release
            _LOGGER.warning("EGL pipeline probe failed; using CPU software rasterizer")
        except (ImportError, RuntimeError, OSError, ValueError):
            _LOGGER.warning(
                "GPU rasterizer unavailable; using CPU software rasterizer",
                exc_info=True,
            )
    else:
        _LOGGER.warning("PyOpenGL not installed; using CPU software rasterizer")

    return render_scene_software, (lambda: None)


class RendererContainer:
    """Wire Renderer capabilities into the renderer aggregate."""

    def __init__(self, ffmpeg_path: str = "ffmpeg") -> None:
        self._render_context = CapabilitiesRenderContext()
        self._surface_manager = CapabilitiesSurfaceManager()
        render_fn, release_fn = _select_raster_backend()
        self._frame_rasterizer = CapabilitiesFrameRasterizer(
            render_fn=render_fn,
            release_fn=release_fn,
        )
        self._video_encoder = CapabilitiesVideoEncoder(ffmpeg_path=ffmpeg_path)
        self._capabilities = {
            "render_context": self._render_context,
            "surface_manager": self._surface_manager,
            "frame_rasterizer": self._frame_rasterizer,
            "video_encoder": self._video_encoder,
        }
        dependencies = RendererDependencies(
            render_context=self._render_context,
            surface_manager=self._surface_manager,
            frame_rasterizer=self._frame_rasterizer,
            video_encoder=self._video_encoder,
        )
        self._orchestrator = RendererOrchestrator(dependencies)

    @property
    def render_context(self) -> RenderContextProtocol:
        """Return the injected render-context capability."""
        return self._render_context

    @property
    def surface_manager(self) -> SurfaceManagerProtocol:
        """Return the injected surface-manager capability."""
        return self._surface_manager

    @property
    def frame_rasterizer(self) -> FrameRasterizerProtocol:
        """Return the injected frame-rasterizer capability."""
        return self._frame_rasterizer

    @property
    def video_encoder(self) -> VideoEncoderProtocol:
        """Return the injected video-encoder capability."""
        return self._video_encoder

    @property
    def orchestrator(self) -> RendererAggregate:
        """Return the Renderer aggregate."""
        return self._orchestrator

    @property
    def capabilities(self) -> dict[str, object]:
        """Return the wired capability instances."""
        return dict(self._capabilities)


def build_renderer_feature(
    ffmpeg_path: str = "ffmpeg",
) -> dict[str, object]:
    """Build the Renderer feature graph for an application entry point."""
    container = RendererContainer(ffmpeg_path=ffmpeg_path)
    return {
        "capabilities": container.capabilities,
        "renderer_orchestrator": container.orchestrator,
        "container": container,
    }


__all__ = ["RendererContainer", "build_renderer_feature"]
