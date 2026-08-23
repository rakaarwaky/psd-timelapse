"""Canvas mapping capability implementation."""

from __future__ import annotations

import math

from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesCanvasMapping(CanvasMappingProtocol):
    """Create the shared 9:16 canvas mapping for one compositor run."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract  ──
    def build_canvas_mapping(
        self,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: CanvasRect | None = None,
    ) -> CanvasMapping:
        """Create the shared 9:16 mapping for one compositor run."""
        # Step 1: Reject non-positive output dimensions.
        self._validate_output_size(output_size)
        # Step 2: Reject non-positive scene dimensions.
        self._validate_scene_size(scene_size)
        # Step 3: Reject non-finite scene origin coordinates.
        self._validate_scene_origin(scene_origin)
        # Step 4: Build the shared mapping from validated bounds.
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
        """Return a CanvasMapping capability with default configuration."""
        return cls()

    @staticmethod
    def _validate_output_size(output_size: tuple[int, int]) -> None:
        """Reject non-positive output dimensions."""
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError("CanvasMapping output_size must be positive")

    @staticmethod
    def _validate_scene_size(scene_size: tuple[int, int]) -> None:
        """Reject non-positive scene dimensions."""
        scene_width, scene_height = scene_size
        if scene_width <= 0 or scene_height <= 0:
            raise ValueError(
                "CanvasMapping scene_size must be positive, got "
                f"({scene_width}, {scene_height})"
            )

    @staticmethod
    def _validate_scene_origin(scene_origin: tuple[float, float]) -> None:
        """Reject non-finite origin coordinates."""
        origin_x, origin_y = scene_origin
        if not all(
            isinstance(value, (int, float)) and math.isfinite(value)
            for value in (origin_x, origin_y)
        ):
            raise ValueError(
                f"CanvasMapping scene_origin must be finite, "
                f"got ({origin_x}, {origin_y})"
            )
