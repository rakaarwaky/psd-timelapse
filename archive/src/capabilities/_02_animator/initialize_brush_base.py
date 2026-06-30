"""
Module: initialize_brush_base.py

Tujuan:
    Menstandarkan inisialisasi brush cursor entity.

Masalah:
    Base brush entity belum mempunyai utility inisialisasi di
    capability layer yang memakai taxonomy langsung.

Solusi:
    BrushBaseInitializer menyediakan factory method yang memakai
    BrushCursorEntityBase taxonomy untuk inisialisasi brush state.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    BrushCursorEntityBase,
)


def get_brush_diameter(brush: BrushCursorEntityBase) -> float:
    """Ambil diameter brush saat ini."""
    return brush.diameter


def get_effective_radius(brush: BrushCursorEntityBase) -> float:
    """Ambil radius efektif (setelah pressure modifier)."""
    return brush.effective_radius


def get_effective_opacity(brush: BrushCursorEntityBase) -> float:
    """Ambil opacity efektif (setelah flow dan pressure)."""
    return brush.effective_opacity


def is_brush_painting(brush: BrushCursorEntityBase) -> bool:
    """Cek apakah brush sedang aktif melukis."""
    return brush.is_active and brush.is_painting


__all__ = [
    "get_brush_diameter",
    "get_effective_radius",
    "get_effective_opacity",
    "is_brush_painting",
]
