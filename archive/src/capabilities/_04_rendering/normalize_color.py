"""
Module: normalize_color.py

Tujuan:
    Menyatukan representasi warna untuk preview dan output rendering.

Masalah:
    Pipeline masih menerima format warna campuran (hex string, tuple,
    float 0-1) tanpa satu titik normalisasi domain.

Solusi:
    ColorNormalizer mengonversi semua input warna ke Color taxonomy
    canonical dan menyediakan interpolasi untuk transisi warna.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    Color,
)

from typing import Union


def normalize_color(
    value: Union[str, tuple, Color],
) -> Color:
    """
    Normalisasi input warna ke Color taxonomy.

    Mendukung:
    - hex string ('#FF0000')
    - tuple (r, g, b) atau (r, g, b, a)
    - Color instance (pass-through)
    """
    if isinstance(value, Color):
        return value

    if isinstance(value, str):
        return Color.from_hex(value)

    if isinstance(value, (tuple, list)):
        if len(value) == 3:
            return Color(r=value[0], g=value[1], b=value[2])
        elif len(value) >= 4:
            return Color(r=value[0], g=value[1], b=value[2], a=value[3])

    return Color.black()


def lerp_color(start: Color, end: Color, t: float) -> Color:
    """Interpolasi linear antara dua warna."""
    return start.lerp(end, t)


def color_to_css(color: Color) -> str:
    """Konversi Color ke CSS rgba() string."""
    return f"rgba({color.r}, {color.g}, {color.b}, {color.a / 255:.2f})"


__all__ = ["normalize_color", "lerp_color", "color_to_css"]
