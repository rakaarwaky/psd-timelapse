"""
Module: Adapter_Pillow_Backend.py

Tujuan:
    Implementasi CompositingBackend menggunakan library Pillow (CPU).

Masalah:
    Dibutuhkan fallback yang andal jika perangkat keras tidak memiliki GPU atau library CuPy tidak terinstall.

Solusi:
    CpuBackendAdapter menyediakan operasi komposisi gambar (resize, paste, alpha_composite) berbasis CPU menggunakan library Pillow.
"""

from typing import Any

from PIL import Image

from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositing_backend import (
    CompositingBackend,
)


class CpuBackendAdapter(CompositingBackend):
    """
    Pillow-based backend adapter.
    """

    def copy(self, image: Any) -> Any:
        if hasattr(image, "copy"):
            return image.copy()
        return image

    def resize(self, image: Any, size: tuple[int, int]) -> Any:
        if isinstance(image, Image.Image):
            return image.resize(size, Image.Resampling.LANCZOS)
        return image

    def paste(self, target: Any, source: Any, pos: tuple[int, int]) -> None:
        if isinstance(target, Image.Image) and isinstance(source, Image.Image):
            # source is used as mask too for alpha pasting
            target.paste(source, pos, source if source.mode == "RGBA" else None)

    def get_size(self, image: Any) -> tuple[int, int]:
        if isinstance(image, Image.Image):
            return image.size
        if hasattr(image, "shape"):
            return image.shape[1], image.shape[0]
        return (0, 0)

    def is_rgba(self, image: Any) -> bool:
        if isinstance(image, Image.Image):
            return image.mode == "RGBA"
        return False

    def create_blank(
        self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)
    ) -> Any:
        return Image.new("RGBA", (width, height), color)

    def alpha_composite(self, base: Any, overlay: Any) -> Any:
        if not isinstance(base, Image.Image):
            return overlay
        if not isinstance(overlay, Image.Image):
            return base

        if base.mode != "RGBA":
            base = base.convert("RGBA")
        if overlay.mode != "RGBA":
            overlay = overlay.convert("RGBA")

        return Image.alpha_composite(base, overlay)

    def to_device(self, image: Any) -> Any:
        # For CPU, device is just PIL Image
        if not isinstance(image, Image.Image):
            # Try to convert from numpy if it looks like one
            try:
                import numpy as np

                if isinstance(image, np.ndarray):
                    return Image.fromarray(image)
            except ImportError:
                pass
        return image
