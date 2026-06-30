"""
Module: resolve_direction.py

Tujuan:
    Menetapkan arah gerak/vektor semantik lintas capability.

Masalah:
    Logic arah gerak belum memakai taxonomy spesifik, masih
    mengandalkan string literal atau boolean flag.

Solusi:
    DirectionResolver menormalisasi input arah menjadi LayoutDirection
    enum dari taxonomy dan menyediakan utility untuk axis detection.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    LayoutDirection,
)


def resolve_direction(raw: str) -> LayoutDirection:
    """
    Normalisasi string input menjadi LayoutDirection enum.
    Fallback ke HORIZONTAL jika tidak dikenali.
    """
    normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
    try:
        return LayoutDirection(normalized)
    except ValueError:
        try:
            return LayoutDirection[normalized.upper()]
        except KeyError:
            return LayoutDirection.HORIZONTAL


def is_primary_axis(direction: LayoutDirection) -> bool:
    """
    Cek apakah direction berada di primary axis (horizontal/vertical).
    Diagonal dianggap bukan primary.
    """
    return direction.is_horizontal or direction.is_vertical


def get_motion_vector(direction: LayoutDirection) -> tuple[float, float]:
    """
    Konversi LayoutDirection ke unit vector (dx, dy) untuk motion path.
    """
    vectors = {
        LayoutDirection.HORIZONTAL: (1.0, 0.0),
        LayoutDirection.VERTICAL: (0.0, 1.0),
        LayoutDirection.DIAGONAL_DOWN: (0.707, 0.707),
        LayoutDirection.DIAGONAL_UP: (0.707, -0.707),
    }
    return vectors.get(direction, (1.0, 0.0))


__all__ = ["resolve_direction", "is_primary_axis", "get_motion_vector"]
