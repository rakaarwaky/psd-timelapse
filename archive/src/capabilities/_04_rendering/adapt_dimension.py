"""
Module: adapt_dimension.py

Tujuan:
    Menstandarkan dimensi 2D/3D untuk render planning.

Masalah:
    Perhitungan ukuran masih menggunakan tuple bebas tanpa validasi
    domain dan tanpa tipe taxonomy yang kuat.

Solusi:
    DimensionAdapter mengonversi tuple/dict mentah ke PixelDimension
    canonical dari taxonomy dan menyediakan utility untuk aspect-ratio
    aware scaling.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    PixelDimension,
)


def adapt_dimension(width: int, height: int) -> PixelDimension:
    """
    Buat PixelDimension dari raw width/height.
    """
    return PixelDimension(width=width, height=height)


def scale_dimension_to_fit(
    source: PixelDimension,
    max_width: int,
    max_height: int,
) -> PixelDimension:
    """
    Scale source agar muat di bounding box max_width x max_height,
    menjaga aspect ratio.
    """
    ratio_w = max_width / source.width if source.width > 0 else 1.0
    ratio_h = max_height / source.height if source.height > 0 else 1.0
    ratio = min(ratio_w, ratio_h, 1.0)  # tidak perbesar, hanya perkecil

    return PixelDimension(
        width=int(source.width * ratio),
        height=int(source.height * ratio),
    )


def is_hd(dim: PixelDimension) -> bool:
    """Cek apakah dimensi memenuhi standar HD (≥1280x720)."""
    return dim.width >= 1280 and dim.height >= 720


__all__ = ["adapt_dimension", "scale_dimension_to_fit", "is_hd"]
