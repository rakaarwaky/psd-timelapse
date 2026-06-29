"""
Module: resolve_action_hint.py

Tujuan:
    Memberi petunjuk aksi ke engine animasi dari layer naming.

Masalah:
    Planner animasi belum memakai hint taxonomy yang diekstrak
    dari konvensi penamaan layer PSD.

Solusi:
    ActionHintResolver memakai ActionHint taxonomy untuk
    mengekstrak dan menerapkan hint animasi dari nama layer.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    ActionHint,
)


def extract_action_hint(layer_name: str) -> tuple[ActionHint, str]:
    """
    Ekstrak ActionHint dari nama layer.
    Returns: (hint, clean_name tanpa prefix hint).
    """
    return ActionHint.from_name(layer_name)


def should_force_drag(hint: ActionHint) -> bool:
    """Cek apakah hint memaksa animasi DRAG."""
    return hint == ActionHint.DRAG


def should_force_brush(hint: ActionHint) -> bool:
    """Cek apakah hint memaksa animasi BRUSH."""
    return hint == ActionHint.BRUSH


def has_hint(hint: ActionHint) -> bool:
    """Cek apakah ada hint spesifik (bukan NONE)."""
    return hint.is_specified()


__all__ = [
    "extract_action_hint",
    "should_force_drag",
    "should_force_brush",
    "has_hint",
]
