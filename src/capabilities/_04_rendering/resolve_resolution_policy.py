"""
Module: resolve_resolution_policy.py

Tujuan:
    Menetapkan kontrak resolusi output lintas adaptor rendering.

Masalah:
    Resolusi masih diolah sebagai tuple tanpa validasi unified
    dan tanpa konstanta domain standar.

Solusi:
    ResolutionPolicy memakai Resolution dan konstanta dari taxonomy
    untuk memvalidasi dan menstandarkan resolusi output.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    KNOWN_RESOLUTIONS,
    MAGIC_720,
    MAGIC_1080,
    Resolution,
)


def validate_resolution(width: int, height: int) -> Resolution:
    """
    Validasi dan bungkus raw width/height menjadi Resolution taxonomy.
    Minimum 1x1 pixel.
    """
    safe_w = max(1, width)
    safe_h = max(1, height)
    return Resolution(width=safe_w, height=safe_h)


def is_standard_resolution(res: Resolution) -> bool:
    """Cek apakah resolusi termasuk resolusi standar yang dikenal."""
    return (res.width, res.height) in [(r.width, r.height) for r in KNOWN_RESOLUTIONS]


def clamp_to_hd(res: Resolution) -> Resolution:
    """Clamp resolusi minimum ke HD (720p) sesuai orientasi."""
    if res.is_portrait:
        return Resolution(
            width=max(res.width, MAGIC_720),
            height=max(res.height, MAGIC_720 * 16 // 9),
        )
    return Resolution(
        width=max(res.width, MAGIC_720 * 16 // 9),
        height=max(res.height, MAGIC_720),
    )


def clamp_to_full_hd(res: Resolution) -> Resolution:
    """Clamp resolusi minimum ke Full HD (1080p) sesuai orientasi."""
    if res.is_portrait:
        return Resolution(
            width=max(res.width, MAGIC_1080),
            height=max(res.height, MAGIC_1080 * 16 // 9),
        )
    return Resolution(
        width=max(res.width, MAGIC_1080 * 16 // 9),
        height=max(res.height, MAGIC_1080),
    )


__all__ = [
    "validate_resolution",
    "is_standard_resolution",
    "clamp_to_hd",
    "clamp_to_full_hd",
]
