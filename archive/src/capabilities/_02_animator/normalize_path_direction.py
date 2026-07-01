"""
Module: normalize_path_direction.py

Tujuan:
    Menetapkan arah path agar playback konsisten.

Masalah:
    Direction path belum menggunakan taxonomy khusus,
    masih memakai string ad-hoc yang rawan inkonsistensi.

Solusi:
    PathDirectionNormalizer memakai PathDirection taxonomy untuk
    menormalisasi arah gerakan saat generate keyframe.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    PathDirection,
)


def normalize_path_direction(raw: str) -> PathDirection:
    """
    Normalisasi string ke PathDirection enum.
    Mendukung: 'up', 'down', 'left', 'right', 'clockwise', dll.
    Fallback ke RIGHT.
    """
    normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
    try:
        return PathDirection(normalized)
    except ValueError:
        try:
            return PathDirection[normalized.upper()]
        except KeyError:
            return PathDirection.RIGHT


def get_direction_vector(
    direction: PathDirection,
    magnitude: float = 1.0,
) -> tuple[float, float]:
    """Konversi PathDirection ke displacement vector."""
    return direction.get_vector(magnitude)


def reverse_direction(direction: PathDirection) -> PathDirection:
    """Dapatkan arah sebaliknya."""
    return direction.get_opposite()


__all__ = [
    "normalize_path_direction",
    "get_direction_vector",
    "reverse_direction",
]
