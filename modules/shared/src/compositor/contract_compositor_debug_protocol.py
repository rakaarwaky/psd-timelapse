"""Contract for Compositor visual-debug frame composition (ARCH S1).

Surfaces ask for a diagnostic frame and get a written file back. Scene-graph
assembly, software rasterization and overlay drawing stay behind this protocol
so no surface builds a ``SceneFrame`` by hand.
"""

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.compositor.taxonomy_compositor_debug_vo import (
    DebugCursorFrameRequestVO,
    DebugFrameRequestVO,
)


class ICompositorDebugProtocol(ABC):
    """Public promise of the debug composition capability."""

    @abstractmethod
    def compose_debug_frame(self, request: DebugFrameRequestVO) -> FilePath:
        """Rasterize one mockup frame, draw the safe-area grid, save as PNG.

        Args:
            request: Layers, camera, frame index, fps and destination path.

        Returns:
            The path the frame was written to.
        """

    @abstractmethod
    def compose_cursor_frame(self, request: DebugCursorFrameRequestVO) -> FilePath:
        """Composite one cursor overlay onto the checkerboard backdrop.

        Args:
            request: Optional cursor overlay, frame index and destination path.

        Returns:
            The path the frame was written to.
        """


__all__ = ["ICompositorDebugProtocol"]
