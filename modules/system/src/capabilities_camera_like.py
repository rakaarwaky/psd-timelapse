"""
Module: camera_like.py

Tujuan:
    Mapper untuk entitas yang berperilaku seperti kamera (camera-like).

Masalah:
    Berbagai objek domain memiliki properti spasial yang berbeda namun perlu diperlakukan secara seragam oleh engine animasi.

Solusi:
    Menerjemahkan atribut objek domain ke dalam kontrak kamera yang dipahami oleh sistem koordinat.
"""

from src.core._02_capabilities._05_system.system_protocol import (
    CameraLike,
)


def is_camera_like(obj: object) -> bool:
    """Check if obj satisfies the CameraLike protocol."""
    return isinstance(obj, CameraLike)


def _exports():
    return ["CameraLike", "is_camera_like"]


__all__ = _exports()
