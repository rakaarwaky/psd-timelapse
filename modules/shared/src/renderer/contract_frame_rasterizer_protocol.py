"""Frame rasterizer protocol for SceneFrame to raw pixel conversion."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

import numpy as np

from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame
from modules.shared.src.renderer.taxonomy_renderer_vo import FrameBufferBytesVO


class FrameRasterizerProtocol(ABC):
    """Contract for rasterizing one SceneFrame into raw RGBA bytes.

    Every method is abstract. Optional GPU backends override the batch,
    numpy, and accumulated variants; CPU backends provide their own
    concrete implementations. No method carries a default body in the
    contract (AES402).
    """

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
        """Rasterize a shutter group and return the single accumulated frame."""
        ...

    @abstractmethod
    def release(self) -> None:
        """Release per-session raster resources deterministically."""
        ...


__all__ = ["FrameRasterizerProtocol"]
