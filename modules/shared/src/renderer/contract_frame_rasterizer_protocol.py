"""Frame rasterizer protocol for SceneFrame to raw pixel conversion."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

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

    @abstractmethod
    def release(self) -> None:
        """Release per-session raster resources deterministically."""


__all__ = ["FrameRasterizerProtocol"]
