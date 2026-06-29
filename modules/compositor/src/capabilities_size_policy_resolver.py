"""
Module: resolve_size_policy.py

Tujuan:
    Menstandarkan ukuran asset/layer sebelum compositing.

Masalah:
    Sizing masih bergantung dict sementara tanpa tipe kuat,
    membuat validasi dan consistency check sulit dilakukan.

Solusi:
    SizePolicy memakai Size value object dari taxonomy untuk
    menerapkan aturan sizing (minimum, maximum, default) pada
    elemen komposisi sebelum di-render.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    Size,
)
from src.core._02_capabilities._05_system.system_protocol import from_dto

_MIN_SIZE = 1.0
_MAX_SIZE = 10000.0


def apply_size_policy(
    requested: float,
    min_px: float = _MIN_SIZE,
    max_px: float = _MAX_SIZE,
) -> Size:
    """
    Terapkan policy: clamp nilai ke range [min_px, max_px],
    kembalikan Size taxonomy.
    """
    clamped = max(min_px, min(max_px, requested))
    return Size(pixels=clamped)


def size_from_dict(data: dict) -> Size:
    """Deserialisasi Size dari dict."""
    return from_dto(data, Size)


def default_brush_size() -> Size:
    """Kembalikan ukuran brush default dari taxonomy."""
    return Size.default_brush()


def default_cursor_size() -> Size:
    """Kembalikan ukuran cursor default dari taxonomy."""
    return Size.default_cursor()


__all__ = [
    "apply_size_policy",
    "size_from_dict",
    "default_brush_size",
    "default_cursor_size",
]
