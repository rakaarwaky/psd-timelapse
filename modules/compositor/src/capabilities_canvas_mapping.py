"""Canvas mapping capability implementation."""

from __future__ import annotations

from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesCanvasMapping(CanvasMappingProtocol):
    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def build_canvas_mapping(
        self,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: CanvasRect | None = None,
    ) -> CanvasMapping:
        """Create the shared 9:16 mapping for one compositor run."""
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError("CanvasMapping output_size must be positive")
            
        return CanvasMapping.from_scene_bounds(
            output_size=output_size,
            scene_size=scene_size,
            scene_origin=scene_origin,
            document_rect=document_rect,
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "CapabilitiesCanvasMapping()"

    @classmethod
    def create_default(cls) -> CapabilitiesCanvasMapping:
        return cls()
