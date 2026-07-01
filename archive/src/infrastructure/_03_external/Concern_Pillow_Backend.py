"""
Module: Concern_Pillow_Backend.py

Tujuan:
    Helper abstraksi fungsionalitas Backend untuk renderer Pillow.

Masalah:
    Kebutuhan antarmuka yang konsisten untuk manipulasi gambar di level adapter.

Solusi:
    Menyediakan wrapper fungsional untuk operasi copy, resize, dan paste menggunakan PIL.
"""

from typing import Any

try:
    from PIL import Image

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False
    Image = None


# Stubbed due to missing CompositingBackend
class Concern_Pillow_Backend:
    """Reference implementation using PIL."""

    def copy(self, image: Any) -> Any:
        return image.copy()

    def resize(self, image: Any, size: tuple[int, int]) -> Any:
        return image.resize(size, Image.Resampling.LANCZOS)

    def paste(self, target: Any, source: Any, pos: tuple[int, int]) -> None:
        if source.mode == "RGBA":
            target.paste(source, pos, source)
        else:
            target.paste(source, pos)

    def get_size(self, image: Any) -> tuple[int, int]:
        return image.size  # type: ignore[no-any-return]

    def is_rgba(self, image: Any) -> bool:
        return image.mode == "RGBA"  # type: ignore[no-any-return]

    def to_device(self, image: Any) -> Any:
        # PIL is already on host
        return image
