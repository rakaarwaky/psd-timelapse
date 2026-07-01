"""
Module: select_brush_path_strategy.py

Tujuan:
    Menentukan tipe jalur kuas untuk simulasi stroke.

Masalah:
    Pemilihan jenis path masih implicit conditionals tanpa
    discriminator domain yang terpusat.

Solusi:
    BrushPathStrategySelector memakai BrushPathType taxonomy
    sebagai discriminator untuk memilih strategi path.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    BrushPathType,
)


def select_path_type(raw: str) -> BrushPathType:
    """
    Normalisasi string ke BrushPathType enum.
    Fallback ke STRAIGHT.
    """
    normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
    try:
        return BrushPathType(normalized)
    except ValueError:
        try:
            return BrushPathType[normalized.upper()]
        except KeyError:
            return BrushPathType.STRAIGHT


def needs_control_points(path_type: BrushPathType) -> bool:
    """Cek apakah path type memerlukan control points."""
    return path_type.requires_control_points


def is_curve_path(path_type: BrushPathType) -> bool:
    """Cek apakah path type menggunakan kurva."""
    return path_type.is_curved


__all__ = ["select_path_type", "needs_control_points", "is_curve_path"]
