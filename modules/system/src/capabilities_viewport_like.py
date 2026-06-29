"""
Module: viewport_like.py

Tujuan:
    Mapper untuk entitas viewport (jendela pandang).

Masalah:
    Sinkronisasi antara dimensi canvas PSD dengan output rendering video.

Solusi:
    Memetakan batas-batas visual (bounding box) ke dalam koordinat viewport standar.
"""

from src.core._02_capabilities._05_system.system_protocol import (
    ViewportLike,
)


def is_viewport_like(obj: object) -> bool:
    """Check if obj satisfies the ViewportLike protocol."""
    return isinstance(obj, ViewportLike)


def _exports():
    return ["ViewportLike", "is_viewport_like"]


__all__ = _exports()
