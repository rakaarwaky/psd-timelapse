"""Composition root for the Renderer feature."""

from __future__ import annotations

import functools
import logging
import os
from collections.abc import Callable, Sequence

import numpy as np
from PIL import Image

from modules.renderer.src.agent_renderer_orchestrator import RendererOrchestrator
from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.renderer.src.capabilities_render_context import (
    CapabilitiesRenderContext,
)
from modules.renderer.src.capabilities_renderer_protocol import RendererCapability
from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.renderer.src.capabilities_video_encoder import CapabilitiesVideoEncoder
from modules.renderer.src.contract_frame_rasterizer_protocol import (
    IFrameRasterizerProtocol,
)
from modules.renderer.src.contract_render_context_protocol import (
    IRenderContextProtocol,
)
from modules.renderer.src.contract_surface_manager_protocol import (
    ISurfaceManagerProtocol,
)
from modules.renderer.src.contract_video_encoder_protocol import (
    IVideoEncoderProtocol,
)
from modules.shared.src.contract_renderer_aggregate import (
    RendererAggregate,
    RendererDependencies,
)
from modules.shared.src.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.taxonomy_renderer_vo import (
    RenderBackendKind,
)
from modules.shared.src.utility_software_rasterizer import (
    render_scene_software,
)

_LOGGER = logging.getLogger(__name__)

_gpu_release: Callable[[], None] | None
_gpu_render_frame: (
    Callable[..., Image.Image] | None
)  # render_frame(scene_frame: SceneFrame, surface_manager: SurfaceImageResolver | None)
_gpu_render_batch: Callable[..., list[Image.Image]] | None
_gpu_render_batch_np: (
    Callable[..., list[np.ndarray]] | None
)  # render_batch_np(scene_frames, surface_manager=...)
_gpu_render_interp: (
    Callable[..., Image.Image] | None
)  # render_interp(start, end, progress, surface_manager=...)
_gpu_render_batch_accumulated: (
    Callable[..., Image.Image] | None
)  # render_batch_accumulated(frames, weights, surface_manager=...)

try:
    from modules.renderer.src.utility_gpu_rasterizer import (
        release as _gpu_release,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch as _gpu_render_batch,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch_accumulated as _gpu_render_batch_accumulated,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch_interp as _gpu_render_interp,
    )
    from modules.renderer.src.utility_gpu_rasterizer import (
        render_batch_np as _gpu_render_batch_np,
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
    _gpu_render_batch = None
    _gpu_render_batch_np = None
    _gpu_render_interp = None
    _gpu_render_batch_accumulated = None


def _cpu_fn(
    surface_manager: ISurfaceManagerProtocol,
) -> Callable[[SceneFrame], Image.Image]:
    return functools.partial(render_scene_software, surface_manager=surface_manager)


def _select_raster_backend(
    render_context: IRenderContextProtocol,
    surface_manager: ISurfaceManagerProtocol,
) -> tuple[
    Callable[[SceneFrame], Image.Image],
    Callable[[Sequence[SceneFrame]], list[Image.Image]] | None,
    Callable[[Sequence[SceneFrame]], list[np.ndarray]] | None,
    Callable[[Sequence[SceneFrame], Sequence[float]], Image.Image] | None,
    Callable[[], None] | None,
    Callable[[SceneFrame, SceneFrame, float], Image.Image] | None,
]:
    """Resolve the raster backend from the render context's single probe.

    Set PSD_RASTER_BACKEND=cpu to skip GPU probing entirely (required on
    CPU-only hosts such as CI runners, where Mesa's software EGL would
    otherwise "succeed" and make every frame pathologically slow).
    GPU rasterization is otherwise the default; when the EGL/PyOpenGL pipeline
    cannot be initialised (headless CI, missing EGL platform, no GPU device),
    degrade to the Pillow CPU software rasterizer so rendering still succeeds.

    Backend resolution belongs to the render context (FRD-001): the container
    consumes ``probe_backend()`` instead of initializing the pipeline itself,
    so the process-global EGL pipeline is probed exactly once, at the
    configured output size.

    Whichever backend wins, the surface manager is bound into it so layer
    pixels are decoded and cached exactly once per frame (FRD-002).
    """
    if os.environ.get("PSD_RASTER_BACKEND", "").strip().lower() == "cpu":
        _LOGGER.info("raster backend forced to CPU via PSD_RASTER_BACKEND")
        return (_cpu_fn(surface_manager), None, None, None, None, None)

    if _gpu_render_frame is None:
        _LOGGER.warning("PyOpenGL not installed; using CPU software rasterizer")
        return (_cpu_fn(surface_manager), None, None, None, None, None)

    try:
        backend = render_context.probe_backend()
    except (ImportError, RuntimeError, OSError, ValueError):
        _LOGGER.warning(
            "GPU rasterizer unavailable; using CPU software rasterizer",
            exc_info=True,
        )
        backend = RenderBackendKind.CPU

    if backend is RenderBackendKind.GPU:
        _LOGGER.info("raster backend: GPU (EGL/PyOpenGL)")
        gpu_accum_fn: (
            Callable[[Sequence[SceneFrame], Sequence[float]], Image.Image] | None
        ) = (
            functools.partial(
                _gpu_render_batch_accumulated, surface_manager=surface_manager
            )
            if _gpu_render_batch_accumulated is not None
            else None
        )
        gpu_batch_fn: Callable[[Sequence[SceneFrame]], list[Image.Image]] | None = (
            functools.partial(_gpu_render_batch, surface_manager=surface_manager)
            if _gpu_render_batch is not None
            else None
        )
        gpu_batch_np_fn: Callable[[Sequence[SceneFrame]], list[np.ndarray]] | None = (
            functools.partial(_gpu_render_batch_np, surface_manager=surface_manager)
            if _gpu_render_batch_np is not None
            else None
        )
        gpu_interp_fn: Callable[[SceneFrame, SceneFrame, float], Image.Image] | None = (
            functools.partial(_gpu_render_interp, surface_manager=surface_manager)
            if _gpu_render_interp is not None
            else None
        )
        gpu_frame_fn: Callable[[SceneFrame], Image.Image] = functools.partial(
            _gpu_render_frame, surface_manager=surface_manager
        )
        return (
            gpu_frame_fn,
            gpu_batch_fn,
            gpu_batch_np_fn,
            gpu_accum_fn,
            _gpu_release,
            gpu_interp_fn,
        )

    _LOGGER.warning("EGL pipeline probe failed; using CPU software rasterizer")
    return (_cpu_fn(surface_manager), None, None, None, None, None)


class RendererContainer:
    """Wire Renderer capabilities into the renderer aggregate."""

    def __init__(self, ffmpeg_path: str = "ffmpeg") -> None:
        self._render_context = CapabilitiesRenderContext()
        self._surface_manager = CapabilitiesSurfaceManager()
        (
            render_fn,
            render_batch_fn,
            render_batch_np_fn,
            render_batch_accumulated_fn,
            release_fn,
            render_interp_fn,
        ) = _select_raster_backend(self._render_context, self._surface_manager)
        self._frame_rasterizer = CapabilitiesFrameRasterizer(
            render_fn=render_fn,
            release_fn=release_fn,
            render_batch_fn=render_batch_fn,
            render_batch_np_fn=render_batch_np_fn,
            render_interp_fn=render_interp_fn,
            render_batch_accumulated_fn=render_batch_accumulated_fn,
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
        self._capability = RendererCapability(
            render_context=self._render_context,
            surface_manager=self._surface_manager,
            frame_rasterizer=self._frame_rasterizer,
            video_encoder=self._video_encoder,
        )
        self._orchestrator = RendererOrchestrator(dependencies, self._capability)

    @property
    def render_context(self) -> IRenderContextProtocol:
        """Return the injected render-context capability."""
        return self._render_context

    @property
    def surface_manager(self) -> ISurfaceManagerProtocol:
        """Return the injected surface-manager capability."""
        return self._surface_manager

    @property
    def frame_rasterizer(self) -> IFrameRasterizerProtocol:
        """Return the injected frame-rasterizer capability."""
        return self._frame_rasterizer

    @property
    def video_encoder(self) -> IVideoEncoderProtocol:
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
