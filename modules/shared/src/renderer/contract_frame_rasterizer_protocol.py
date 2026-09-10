"""Frame rasterizer protocol for SceneFrame to raw pixel conversion."""

from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.taxonomy_renderer_vo import FrameBufferBytesVO


class FrameRasterizerProtocol(ABC):
    """Contract for rasterizing one SceneFrame into raw RGBA bytes."""

    @abstractmethod
    def rasterize(self, scene_frame: SceneFrame) -> FrameBufferBytesVO:
        """Draw every visible plane and read back raw RGBA pixels."""

    @abstractmethod
    def release(self) -> None:
        """Release per-session raster resources deterministically."""


__all__ = ["FrameRasterizerProtocol"]
