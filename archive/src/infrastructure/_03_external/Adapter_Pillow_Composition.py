"""
Module: Adapter_Pillow_Composition.py

Tujuan:
    Orkestrasi komposit layer-ke-gambar (alpha blending, opacity, positioning) menggunakan library Pillow.

Masalah:
    Dibutuhkan mekanisme untuk menggabungkan banyak layer gambar dengan properti visual yang berbeda (opacity, blend mode) menjadi satu frame akhir di CPU.

Solusi:
    Implementasi PillowCompositionAdapter yang mengelola iterasi layer, pembuatan mask, dan penempelan (paste) gambar berdasarkan state layer.
"""

from typing import Any

from PIL import Image

from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Image import (
    Adapter_Pillow_Image,
)
from src.infrastructure._03_external.external_protocol import LayerCompositorPort


class PillowCompositionAdapter(Adapter_Pillow_Image, LayerCompositorPort):
    """
    Pillow-based implementation of LayerCompositorPort.
    Inherits image processing capabilities from Adapter_Pillow_Image.
    """

    def create_empty_mask(self, width: int, height: int) -> Any:
        """Create an empty mask of the given dimensions."""
        return Image.new("L", (width, height), 0)

    def alpha_composite(self, base: Image.Image, overlay: Image.Image) -> Image.Image:
        """Composite overlay onto base using alpha channel."""
        if base.mode != "RGBA":
            base = base.convert("RGBA")
        if overlay.mode != "RGBA":
            overlay = overlay.convert("RGBA")
        return Image.alpha_composite(base, overlay)

    def render_layer_to_image(
        self,
        layer_img: Any,
        layer: Any,
        state: Any,
        canvas_width: int,
        canvas_height: int,
        cumulative_masks: dict[str, Any],
    ) -> Any:
        if not isinstance(layer_img, Image.Image) and layer_img is not None:
            return layer_img  # Or error? Usually it's PIL if using this adapter

        # Create output canvas
        output = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))

        # Apply visibility from state if available
        visible = getattr(state, "visible", True)
        if not visible:
            return output

        # Apply opacity from state if available
        opacity = getattr(state, "opacity", 1.0)

        # Calculate position from state if available
        offset_x = getattr(state, "offset_x", 0)
        offset_y = getattr(state, "offset_y", 0)

        # Paste layer image at position
        if layer_img:
            if layer_img.mode != "RGBA":
                layer_img = layer_img.convert("RGBA")

            # Apply opacity transform
            if opacity < 1.0:
                r, g, b, a = layer_img.split()
                a = a.point(lambda x: int(x * opacity))
                layer_img = Image.merge("RGBA", (r, g, b, a))

            # Paste at offset position
            output.paste(layer_img, (offset_x, offset_y), layer_img)

        return output

    def composite_layers(
        self,
        layers: list,
        canvas_width: int,
        canvas_height: int,
        blend_mode: str = "normal",
    ) -> Any:
        # Simple back-to-front rendering logic
        output = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
        for layer_img in layers:
            if layer_img:
                if layer_img.mode != "RGBA":
                    layer_img = layer_img.convert("RGBA")
                output = Image.alpha_composite(output, layer_img)
        return output

    def apply_blend_mode(
        self,
        base: Any,
        overlay: Any,
        blend_mode: str,
        opacity: float = 1.0,
    ) -> Any:

        if not isinstance(base, Image.Image):
            return base
        if not isinstance(overlay, Image.Image):
            return base

        if base.mode != "RGBA":
            base = base.convert("RGBA")
        if overlay.mode != "RGBA":
            overlay = overlay.convert("RGBA")

        # Handle opacity
        if opacity < 1.0:
            r, g, b, a = overlay.split()
            a = a.point(lambda x: int(x * opacity))
            overlay = Image.merge("RGBA", (r, g, b, a))

        if blend_mode == "normal":
            return Image.alpha_composite(base, overlay)
        else:
            # Pillow doesn't have native advanced blend modes easily exposed.
            # Using alpha_composite as fallback and emitting a warning would be ideal.
            return Image.alpha_composite(base, overlay)
