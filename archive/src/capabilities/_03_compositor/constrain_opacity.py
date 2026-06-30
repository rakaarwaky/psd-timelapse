"""
Module: constrain_opacity.py

Tujuan:
    Menstandarkan alpha blending antar layer di compositing pipeline.

Masalah:
    Perubahan opacity masih menggunakan float bebas tanpa batas domain,
    sehingga bisa terjadi nilai di luar 0-1 yang menyebabkan artefak.

Solusi:
    OpacityConstraint memakai Opacity value object dari taxonomy
    untuk memastikan semua nilai opacity valid dan menyediakan
    utility blending.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    Opacity,
)


def constrain_opacity(raw_value: float) -> Opacity:
    """
    Bungkus float mentah ke Opacity taxonomy (otomatis clamped 0-1).
    """
    return Opacity(value=raw_value)


def opacity_from_percentage(pct: float) -> Opacity:
    """Buat Opacity dari persentase (0-100)."""
    return Opacity.from_percentage(pct)


def blend_opacities(a: Opacity, b: Opacity, factor: float = 0.5) -> Opacity:
    """Blend dua opacity dengan faktor interpolasi."""
    return a.calculate_blend(b, factor)


def is_effectively_invisible(opacity: Opacity, threshold: float = 0.01) -> bool:
    """Cek apakah opacity terlalu rendah untuk di-render (optimisasi skip)."""
    return opacity.value < threshold


__all__ = [
    "constrain_opacity",
    "opacity_from_percentage",
    "blend_opacities",
    "is_effectively_invisible",
]
