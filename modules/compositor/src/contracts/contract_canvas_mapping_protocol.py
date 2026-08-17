from typing import Protocol

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping


class CanvasMappingProtocol(Protocol):
    @classmethod
    def from_scene_bounds(
        cls,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
    ) -> CanvasMapping:
        """Create the shared 9:16 mapping for one compositor run."""

    def animator_delta(self, x: float, y: float) -> tuple[float, float]:
        """Convert canonical animator coordinates into scene delta units."""

    def scene_to_output(self, point: tuple[float, float]) -> tuple[float, float]:
        """Map an extracted scene point into output pixels."""

    def output_to_scene(self, point: tuple[float, float]) -> object:
        """Map output pixels into scene coordinates."""

    def scene_to_world(self, point: tuple[float, float]) -> object:
        """Map extracted scene coordinates into camera world coordinates."""

    def clip_bounds_world(self) -> tuple[float, float, float, float]:
        """Return design-only document clip bounds in world coordinates."""
