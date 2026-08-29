"""Photoshop UI capability delegating rendering to stateless utilities."""

from collections.abc import Mapping, Sequence

from PIL import Image

from modules.compositor.src.utility_photoshop_ui import prepare_photoshop_ui_shell
from modules.shared.src.compositor.contract_photoshop_ui_protocol import (
    PhotoshopUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import CanvasRect


class CapabilitiesPhotoshopUI(PhotoshopUIProtocol):
    """Implement the Photoshop UI protocol through utility functions."""

    # ─── Block 1: Class Definition & Constructor ──────────────

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def generate_photoshop_ui(
        self,
        layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        frame_index: int,
        output_size: tuple[int, int],
        document_rect: CanvasRect,
        total_frames: int,
    ) -> Image.Image:
        """Render one transparent Photoshop shell frame."""
        # Step 1: Delegate shell rendering to the stateless utility while
        # rounding the document rect into integer pixel bounds.
        return prepare_photoshop_ui_shell(
            layers,
            layer_images,
            frame_index,
            output_size,
            (
                round(document_rect.left),
                round(document_rect.top),
                round(document_rect.right),
                round(document_rect.bottom),
            ),
            total_frames,
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesPhotoshopUI()"


__all__ = ["CapabilitiesPhotoshopUI"]
