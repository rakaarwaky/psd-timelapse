"""
Module: apply_reveal_mask.py

Tujuan:
    Menstandarkan pemakaian reveal mask untuk compositing.

Masalah:
    RevealMask masih diakses langsung tanpa utility capability
    yang memakai tipe taxonomy.

Solusi:
    RevealMaskApplicator memakai RevealMask dan VisualRevealStyle
    taxonomy untuk menstandarkan pembuatan dan query mask.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    RevealMask,
    VisualRevealStyle,
)


def resolve_reveal_style(raw: str) -> VisualRevealStyle:
    """
    Normalisasi string ke VisualRevealStyle enum.
    Fallback ke member pertama.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return VisualRevealStyle(normalized.lower())
    except ValueError:
        try:
            return VisualRevealStyle[normalized]
        except KeyError:
            return next(iter(VisualRevealStyle))


def is_mask_complete(mask: RevealMask) -> bool:
    """Cek apakah reveal mask sudah 100% ter-reveal."""
    progress = getattr(mask, "progress", 0.0)
    return progress >= 1.0


def get_mask_progress(mask: RevealMask) -> float:
    """Ambil progress reveal mask (0.0 - 1.0)."""
    return getattr(mask, "progress", 0.0)


__all__ = ["resolve_reveal_style", "is_mask_complete", "get_mask_progress"]
