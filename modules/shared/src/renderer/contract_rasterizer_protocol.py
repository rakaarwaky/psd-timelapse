"""Software-rasterizer contract for compositor debug inspection.

The Compositor debug capability historically called the Renderer's software
rasterizer directly, inverting the documented dependency direction
(compositor -> renderer implementation detail).  This protocol inverts the
edge: the Compositor depends on the shared contract, and the Renderer
provides the concrete implementation.  The dependency now runs
compositor -> shared contract <- renderer.
"""

from abc import ABC, abstractmethod

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame


class IRasterizerProtocol(ABC):
    """Contract for rasterizing one ``SceneFrame`` into an RGBA image."""

    @abstractmethod
    def rasterize(self, scene_frame: SceneFrame) -> Image.Image:
        """Draw every visible plane of ``scene_frame`` onto a transparent canvas."""


__all__ = ["IRasterizerProtocol"]
