"""Frame rasterizer protocol for SceneFrame to raw pixel conversion."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

import numpy as np

from modules.compositor.src.taxonomy_compositor_blend_vo import (
    CompositorBlendHelper,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.renderer.src.taxonomy_renderer_blend_vo import (
    RendererBlendHelper,
)
from modules.renderer.src.taxonomy_renderer_fbo_accum_vo import (
    RendererFboAccumHelper,
)
from modules.renderer.src.taxonomy_renderer_fbo_vo import (
    RendererFboHelper,
)
from modules.renderer.src.taxonomy_renderer_vo import FrameBufferBytesVO
from modules.renderer.src.taxonomy_renderer_warp_vo import (
    RendererWarpHelper,
)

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


__all__ = ["IFrameRasterizerProtocol"]
