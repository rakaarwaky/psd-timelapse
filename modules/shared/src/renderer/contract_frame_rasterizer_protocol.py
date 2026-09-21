"""Frame rasterizer protocol for SceneFrame to raw pixel conversion."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

import numpy as np

from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.taxonomy_renderer_vo import FrameBufferBytesVO


class FrameRasterizerProtocol(ABC):
    """Contract for rasterizing one SceneFrame into raw RGBA bytes."""

    @abstractmethod
    def rasterize(self, scene_frame: SceneFrame) -> FrameBufferBytesVO:
        """Draw every visible plane and read back raw RGBA pixels."""

    def rasterize_batch(
        self, scene_frames: Sequence[SceneFrame]
    ) -> list[FrameBufferBytesVO]:
        """Rasterize a shutter group of sub-samples; default is sequential.

        GPU implementations override this to batch the GL context and PBO
        readback (RENDER-13 option B/C); CPU backends use the default.
        """
        return [self.rasterize(sf) for sf in scene_frames]

    def rasterize_batch_np(
        self, scene_frames: Sequence[SceneFrame]
    ) -> list[np.ndarray]:
        """Rasterize a shutter group and return top-to-bottom RGBA numpy arrays.

        Default converts the ``rasterize_batch`` output; the GPU path
        (RENDER-13 option 2) overrides this to skip the PIL round-trip.
        """
        bufs = self.rasterize_batch(scene_frames)
        h, w = scene_frames[0].output_size
        return [
            np.frombuffer(buf.data, dtype=np.uint8).reshape(h, w, 4) for buf in bufs
        ]

    def rasterize_interp(
        self,
        start_frame: SceneFrame,
        end_frame: SceneFrame,
        progress: float,
    ) -> FrameBufferBytesVO:
        """Rasterize one interpolated shutter sub-sample between two frames.

        The GPU implementation (RENDER-13 option 4) computes the layer model
        matrix lerp directly at draw time, skipping the CPU
        ``interpolate_scene_frame`` call.  CPU backends should override this
        to build the interpolated frame first, then rasterize it.
        """
        from modules.shared.src.renderer.taxonomy_renderer_error import (
            RasterizationError,
        )

        raise RasterizationError(
            "rasterize_interp requires an interpolated-frame backend; "
            "override in the concrete capability"
        )

    @abstractmethod
    def release(self) -> None:
        """Release per-session raster resources deterministically."""


__all__ = ["FrameRasterizerProtocol"]
