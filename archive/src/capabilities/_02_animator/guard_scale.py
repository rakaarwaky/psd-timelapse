"""
Module: guard_scale.py

Tujuan:
    Menjaga kontrak scaling agar tidak menyimpang antar stage.

Masalah:
    Nilai scale belum divalidasi secara terpusat memakai taxonomy Scale2D,
    sehingga bisa terjadi scale 0 atau negatif yang menyebabkan degenerate render.

Solusi:
    ScaleGuard memvalidasi dan meng-clamp Scale2D value object sebelum
    dipakai oleh keyframe interpolation, memastikan scale selalu
    dalam range yang aman.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    Scale2D,
)

_MIN_SCALE = 0.01
_MAX_SCALE = 100.0


def guard_scale(scale: Scale2D) -> Scale2D:
    """
    Clamp Scale2D ke range aman [0.01, 100.0] per axis.
    """
    clamped_x = max(_MIN_SCALE, min(_MAX_SCALE, scale.x))
    clamped_y = max(_MIN_SCALE, min(_MAX_SCALE, scale.y))
    return Scale2D(x=clamped_x, y=clamped_y)


def ensure_uniform(scale: Scale2D) -> Scale2D:
    """
    Jika scale tidak uniform, paksa ke rata-rata kedua axis.
    Berguna untuk maintain aspect ratio saat animasi scaling.
    """
    if scale.is_uniform:
        return scale
    avg = (scale.x + scale.y) / 2
    return Scale2D.uniform(avg)


def is_safe_scale(scale: Scale2D) -> bool:
    """Cek apakah scale berada dalam range aman."""
    return _MIN_SCALE <= scale.x <= _MAX_SCALE and _MIN_SCALE <= scale.y <= _MAX_SCALE


__all__ = ["guard_scale", "ensure_uniform", "is_safe_scale"]
