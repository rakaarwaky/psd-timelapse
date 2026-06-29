"""
Module: operate_camera_entity.py

Tujuan:
    Menstandarkan operasi kamera untuk animator dan rendering.

Masalah:
    Manipulasi kamera masih tersebar tanpa satu titik kontrol
    yang memakai CameraEntity taxonomy.

Solusi:
    CameraEntityOperator memakai CameraEntity taxonomy sebagai
    façade untuk pan, zoom, dan rotate kamera.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    CameraEntity,
)
from src.core._02_capabilities._05_system.system_protocol import to_dto


def camera_to_summary(camera: CameraEntity) -> dict:
    """Konversi CameraEntity ke summary dict untuk debugging/logging."""
    return to_dto(camera)


def get_camera_zoom(camera: CameraEntity) -> float:
    """Ambil zoom level kamera saat ini."""
    return camera.zoom_level


def is_camera_locked(camera: CameraEntity) -> bool:
    """Cek apakah kamera terkunci (tidak bisa digerakkan)."""
    return camera.is_locked


def is_camera_animating(camera: CameraEntity) -> bool:
    """Cek apakah kamera sedang dalam transisi animasi."""
    return camera.is_animating


__all__ = [
    "camera_to_summary",
    "get_camera_zoom",
    "is_camera_locked",
    "is_camera_animating",
]
