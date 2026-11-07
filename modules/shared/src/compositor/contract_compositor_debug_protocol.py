"""Capability seam protocol for the Compositor visual-debug feature.

AES402 moves every per-verb verb off the single-entry-point
``CompositorDebugAggregate.execute`` and onto this named protocol, so the
concrete orchestrator can keep its dispatch arm delegating to one
interface instead of one method per verb. The protocol speaks the layer
boundary in taxonomy VOs only: frame requests are the composition
capability's typed inputs, the debug-subdir and path operands are wrapped
VOs, and a raw ``Image`` never crosses this boundary — the mockup-from-scene
verb returns the rendered frames as a bare object the implementor narrows.
"""

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.compositor.taxonomy_compositor_debug_vo import (
    DebugCursorFrameRequestVO,
    DebugFrameRequestVO,
)


class ICompositorDebugProtocol(ABC):
    """Public promise of the visual-debug composition and run capabilities."""

    @abstractmethod
    def compose_debug_frame(self, request: DebugFrameRequestVO) -> FilePath:
        """Rasterize one mockup frame, draw the safe-area grid, save as PNG.

        Args:
            request: Layers, camera, frame index, fps and destination path.

        Returns:
            The path the frame was written to.
        """
        ...

    @abstractmethod
    def compose_cursor_frame(self, request: DebugCursorFrameRequestVO) -> FilePath:
        """Composite one cursor overlay onto the checkerboard backdrop.

        Args:
            request: Optional cursor overlay, frame index and destination path.

        Returns:
            The path the frame was written to.
        """
        ...


__all__ = ["ICompositorDebugProtocol"]
