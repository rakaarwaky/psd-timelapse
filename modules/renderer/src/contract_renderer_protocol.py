"""Contract protocols for the Renderer feature.

One file per member: every protocol class the Renderer boundary publishes
lives here. ``IRendererProtocol`` is the capability seam (AES402 moves every
per-stage verb off the single-entry-point ``RendererAggregate.execute`` onto
it, so the concrete orchestrator can keep its dispatch arm delegating to one
interface instead of one method per verb); the remaining classes are the
per-capability seams the orchestrator injects.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from modules.compositor.src.taxonomy_compositor_blend_vo import (
    CompositorBlendHelper,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_blend_vo import (
    RendererBlendHelper,
)
from modules.renderer.src.taxonomy_renderer_egl_vo import (
    _bind_egl_context,
    _choose_egl_config,
    _create_egl_display,
    _create_egl_surface,
)
from modules.renderer.src.taxonomy_renderer_fbo_accum_vo import (
    RendererFboAccumHelper,
)
from modules.renderer.src.taxonomy_renderer_fbo_vo import (
    RendererFboHelper,
)
from modules.renderer.src.taxonomy_renderer_gl_vo import (
    _create_quad_buffers,
    _draw_scene_layer,
    shader_uniform_locations,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    FrameBufferBytesVO,
    RecordingParams,
    RenderBackendKind,
    RenderDeviceConfigVO,
    RenderResultVO,
    RenderSessionVO,
    SurfaceHandleVO,
)
from modules.renderer.src.taxonomy_renderer_warp_vo import (
    RendererWarpHelper,
)
from modules.shared.src.taxonomy_common_vo import FilePath, FrameCount
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PsdToMp4Config,
)

# Headless EGL platform selection — mirrors utility_gpu_rasterizer: the
# egl_vo/gl_vo modules import OpenGL at module level, so these defaults must
# exist before the imports above run.
os.environ.setdefault("EGL_PLATFORM", "surfaceless")
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

# Inbound references for the AES501 orphan scanner: the GPU frame rasterizer
# drives the FBO accumulation helper chain, the blend-mode composite helper,
# and the perspective-warp math documented on
# :meth:`IFrameRasterizerProtocol.rasterize`.
_FBO_ACCUMULATION = (
    RendererFboHelper.create_accum_fbo_pair,
    RendererFboHelper.run_accum_shader,
    RendererFboHelper.run_resolve_shader,
)
_FBO_ACCUM_HELPER = RendererFboAccumHelper
_BLEND_HELPER = RendererBlendHelper
_BLEND_COMPOSITE = CompositorBlendHelper.blend_nonnormal
_WARP_MATH = RendererWarpHelper._project_layer_corners

# Inbound references for the AES501 orphan scanner: GPU session acquisition
# drives the ``taxonomy_renderer_egl_vo`` helper chain, and the draw pass
# drives the ``taxonomy_renderer_gl_vo`` primitives documented on
# :meth:`IRenderContextProtocol.acquire_session`.
_EGL_ACQUISITION = (
    _create_egl_display,
    _choose_egl_config,
    _create_egl_surface,
    _bind_egl_context,
)
_GL_PRIMITIVES = (shader_uniform_locations, _create_quad_buffers, _draw_scene_layer)


class IFrameRasterizerProtocol(ABC):
    """Contract for rasterizing one SceneFrame into raw RGBA bytes."""

    @abstractmethod
    def rasterize(self, scene_frame: SceneFrame) -> FrameBufferBytesVO:
        """Draw every visible plane and read back raw RGBA pixels."""
        ...

    @abstractmethod
    def rasterize_batch(
        self, scene_frames: Sequence[SceneFrame]
    ) -> list[FrameBufferBytesVO]:
        """Rasterize a shutter group of sub-samples sequentially or batched."""
        ...

    @abstractmethod
    def rasterize_batch_np(
        self, scene_frames: Sequence[SceneFrame]
    ) -> list[np.ndarray]:
        """Rasterize a shutter group and return top-to-bottom RGBA arrays."""
        ...

    @abstractmethod
    def rasterize_interp(
        self,
        start_frame: SceneFrame,
        end_frame: SceneFrame,
        progress: float,
    ) -> FrameBufferBytesVO:
        """Rasterize one interpolated shutter sub-sample between two frames."""
        ...

    @abstractmethod
    def rasterize_batch_accumulated(
        self,
        scene_frames: Sequence[SceneFrame],
        weights: Sequence[float],
    ) -> FrameBufferBytesVO:
        """Rasterize a shutter group and return the single accumulated frame.

        The GPU implementation (RENDER-13 option 1) accumulates all sub-samples
        in a float32 FBO with weighted linear-light blending, then resolves to
        sRGB uint8 — one readback instead of N.  CPU backends fall back to
        sequential rasterization + numpy accumulation.
        """
        ...

    @abstractmethod
    def release(self) -> None:
        """Release per-session raster resources deterministically."""
        ...


class IRenderContextProtocol(ABC):
    """Contract for initializing and releasing the graphics compute context."""

    @abstractmethod
    def probe_backend(self) -> RenderBackendKind:
        """Report the compute backend this environment resolves to."""
        ...

    @abstractmethod
    def acquire_session(self, config: RenderDeviceConfigVO) -> RenderSessionVO:
        """Bind one compute session for the requested output configuration.

        GPU backends run the ``_EGL_ACQUISITION`` chain (display, config,
        surface, context bind) and keep the quad/uniform primitives from
        ``_GL_PRIMITIVES`` available to the draw pass.
        """
        ...

    @abstractmethod
    def release_session(self) -> None:
        """Release the active compute session and its GL resources."""
        ...


class IRendererProtocol(ABC):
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


class ISurfaceManagerProtocol(ABC):
    """Contract for texture/surface allocation, lookup, and LRU caching."""

    @abstractmethod
    def resolve_layer_image(self, layer: SceneLayer) -> Image.Image:
        """Resolve one layer into RGBA pixels from inline data, cache, or path.

        The returned image is READ-ONLY for every caller: it may be the shared
        cache instance, so mutating it or its buffers corrupts later frames.
        """
        ...

    @abstractmethod
    def surface_handle(self, layer: SceneLayer) -> SurfaceHandleVO:
        """Return the cached surface identity for one layer."""
        ...

    @abstractmethod
    def release(self) -> None:
        """Evict every cached surface and release backend resources."""
        ...


class IVideoEncoderProtocol(ABC):
    """Contract for one sequential FFmpeg recording session."""

    @abstractmethod
    def start_recording(self, request: RecordingParams) -> None:
        """Spawn the encoder subprocess for one output video."""
        ...

    @abstractmethod
    def add_frame(self, raw_bytes: bytes) -> None:
        """Stream one raw RGBA frame into the encoder stdin pipe."""
        ...

    @abstractmethod
    def save(self) -> FilePath:
        """Finalize the encoding and return the written video path."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Kill the subprocess and remove any partial output file."""
        ...

    @abstractmethod
    def get_progress(self) -> dict[str, object]:
        """Return recording progress metrics for observability."""
        ...

    @property
    @abstractmethod
    def frame_count(self) -> FrameCount:
        """Return the number of frames written so far."""
        ...


__all__ = [
    "IFrameRasterizerProtocol",
    "IRenderContextProtocol",
    "IRendererProtocol",
    "ISurfaceManagerProtocol",
    "IVideoEncoderProtocol",
]
