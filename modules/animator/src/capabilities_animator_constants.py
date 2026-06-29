"""
Module: use_animator_constants.py

Tujuan:
    Memusatkan konstanta batas/interpolasi animator dari taxonomy.

Masalah:
    Threshold animator masih tersebar di beberapa file capability,
    membuat perubahan nilai rentan drift.

Solusi:
    Import langsung constants dari taxonomy dan re-export
    untuk digunakan oleh engine animator.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    ANIMATOR_MODULE_NAME,
    CONSTANT_0_5,
    MAX_BRUSH_SIZE,
    MAX_FRAMES_PER_LAYER,
    MIN_BRUSH_SIZE,
    MIN_FRAMES_PER_LAYER,
)


def validate_frame_count(frames: int) -> int:
    """Clamp jumlah frame ke batas taxonomy."""
    return max(MIN_FRAMES_PER_LAYER, min(MAX_FRAMES_PER_LAYER, frames))


def validate_brush_size(size: int) -> int:
    """Clamp ukuran brush ke batas taxonomy."""
    return max(MIN_BRUSH_SIZE, min(MAX_BRUSH_SIZE, size))


def ease_midpoint() -> float:
    """Kembalikan titik tengah easing dari taxonomy."""
    return CONSTANT_0_5


def module_name() -> str:
    """Kembalikan nama modul animator untuk tagging telemetry/log."""
    return ANIMATOR_MODULE_NAME


__all__ = [
    "validate_frame_count",
    "validate_brush_size",
    "ease_midpoint",
    "module_name",
    "ANIMATOR_MODULE_NAME",
]
