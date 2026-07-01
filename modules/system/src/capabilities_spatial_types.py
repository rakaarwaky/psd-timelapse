"""
Module: capabilities_spatial_types.py

Tujuan:
    Consolidated spatial type definitions and type guards.

Masalah:
    Multiple small files (camera_like.py, viewport_like.py) with similar
    type guard patterns scattered across the module.

Solusi:
    Menggabungkan type guards untuk CameraLike dan ViewportLike ke dalam satu file.
"""

from src.core._02_capabilities._05_system.system_protocol import (
    CameraLike,
    ViewportLike,
)


def is_camera_like(obj: object) -> bool:
    """Check if obj satisfies the CameraLike protocol."""
    return isinstance(obj, CameraLike)


def is_viewport_like(obj: object) -> bool:
    """Check if obj satisfies the ViewportLike protocol."""
    return isinstance(obj, ViewportLike)


__all__ = [
    "CameraLike",
    "ViewportLike",
    "is_camera_like",
    "is_viewport_like",
]
