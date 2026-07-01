"""
Module: use_compositor_constants.py

Tujuan:
    Memusatkan konstanta operasional compositor dari taxonomy.

Masalah:
    Magic number compositor masih tersebar di beberapa module
    tanpa satu sumber kebenaran terpusat.

Solusi:
    Import dan re-export constants dari taxonomy compositor_constants
    untuk digunakan oleh seluruh compositor pipeline.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    COMPOSITOR_MODULE_NAME,
    CURSOR_VISIBILITY_THRESHOLD,
    DEFAULT_FEATHER_RADIUS,
    MIN_IMAGE_HEIGHT,
    MIN_IMAGE_WIDTH,
    RGBA_CHANNELS,
    SUBPIXEL_PRECISION_THRESHOLD,
)


def validate_image_dimensions(width: int, height: int) -> bool:
    """Validasi dimensi gambar menggunakan batas minimum taxonomy."""
    return width >= MIN_IMAGE_WIDTH and height >= MIN_IMAGE_HEIGHT


def needs_subpixel_rounding(value: float) -> bool:
    """Cek apakah nilai memerlukan rounding sub-pixel."""
    return abs(value - round(value)) > SUBPIXEL_PRECISION_THRESHOLD


def get_feather_radius() -> float:
    """Kembalikan default feather radius dari taxonomy."""
    return DEFAULT_FEATHER_RADIUS


def is_cursor_visible(opacity: float) -> bool:
    """Cek apakah cursor cukup opaque untuk ditampilkan."""
    return opacity >= CURSOR_VISIBILITY_THRESHOLD


__all__ = [
    "validate_image_dimensions",
    "needs_subpixel_rounding",
    "get_feather_radius",
    "is_cursor_visible",
    "COMPOSITOR_MODULE_NAME",
    "RGBA_CHANNELS",
]
