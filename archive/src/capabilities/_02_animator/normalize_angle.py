"""
Module: normalize_angle.py

Tujuan:
    Menetapkan representasi rotasi yang konsisten di seluruh animator pipeline.

Masalah:
    Rotasi bercampur antara derajat/radian di beberapa flow, menyebabkan
    bug normalisasi (370° vs 10°) dan inkonsistensi antar keyframe.

Solusi:
    AngleNormalizer memakai Angle value object dari taxonomy untuk
    memastikan semua operasi rotasi konsisten dan shortest-path aware.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    Angle,
)


def normalize_rotation(degrees: float) -> Angle:
    """
    Normalisasi sudut mentah ke Angle taxonomy yang di-wrap ke 0-360.
    """
    return Angle(degrees=degrees).normalized


def shortest_rotation_delta(from_degrees: float, to_degrees: float) -> float:
    """
    Hitung delta rotasi terpendek antara dua sudut (-180 to 180).
    Berguna untuk interpolasi animasi agar tidak berputar arah jauh.
    """
    source = Angle(degrees=from_degrees)
    target = Angle(degrees=to_degrees)
    return source.distance_to(target)


def angle_from_radians(radians: float) -> Angle:
    """Factory: buat Angle dari radian, normalisasi otomatis."""
    return Angle.from_radians(radians).normalized


__all__ = ["normalize_rotation", "shortest_rotation_delta", "angle_from_radians"]
