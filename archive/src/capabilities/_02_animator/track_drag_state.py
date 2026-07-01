"""
Module: track_drag_state.py

Tujuan:
    Menstandarkan tracking state drag interaction.

Masalah:
    State drag masih dikelola ad-hoc tanpa tipe domain
    yang canonical dari taxonomy.

Solusi:
    DragStateTracker memakai DragState taxonomy untuk
    melacak lifecycle interaksi drag pada brush cursor.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    DragState,
)


def resolve_drag_state(raw: str) -> DragState:
    """
    Normalisasi string ke DragState enum.
    Fallback ke member pertama.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return DragState(normalized.lower())
    except ValueError:
        try:
            return DragState[normalized]
        except KeyError:
            return next(iter(DragState))


def is_dragging(state: DragState) -> bool:
    """Cek apakah sedang dalam state drag aktif."""
    return state.value in ("dragging", "active", "moving")


def is_idle(state: DragState) -> bool:
    """Cek apakah drag state idle."""
    return state.value in ("idle", "none", "released")


__all__ = ["resolve_drag_state", "is_dragging", "is_idle"]
