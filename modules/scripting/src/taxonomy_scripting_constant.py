"""
Module: use_scripting_constants.py

Tujuan:
    Memusatkan konstanta rule scripting dari taxonomy.

Masalah:
    Magic number masih tersebar di analyzer/generator scripting,
    membuat perubahan aturan bisnis sulit dilacak.

Solusi:
    Import langsung constants dari taxonomy dan re-export
    untuk digunakan oleh modul analisis scripting lainnya.
"""

from __future__ import annotations

try:
    from modules.shared.src.scripting.contract_scripting_protocol import (  # type: ignore[import]
        BACKGROUND_COVERAGE_THRESHOLD,
        HORIZONTAL_ASPECT_RATIO_THRESHOLD,
        MAX_DURATION,
        MIN_DURATION,
        SCRIPTING_MODULE_NAME,
        VERTICAL_ASPECT_RATIO_THRESHOLD,
    )
except Exception:  # pragma: no cover
    BACKGROUND_COVERAGE_THRESHOLD = 0.8
    HORIZONTAL_ASPECT_RATIO_THRESHOLD = 3.0
    VERTICAL_ASPECT_RATIO_THRESHOLD = 1.0 / 3.0
    MAX_DURATION = 6.0
    MIN_DURATION = 2.0
    SCRIPTING_MODULE_NAME = "scripting"


def clamp_duration(raw_duration: float) -> float:
    """Clamp durasi ke batas yang ditetapkan taxonomy."""
    return max(MIN_DURATION, min(MAX_DURATION, raw_duration))


def is_background_layer(coverage_ratio: float) -> bool:
    """Cek apakah layer termasuk background berdasarkan threshold taxonomy."""
    return coverage_ratio >= BACKGROUND_COVERAGE_THRESHOLD


def classify_aspect_ratio(width: float, height: float) -> str:
    """Klasifikasi aspect ratio berdasarkan threshold taxonomy."""
    if height == 0:
        return "invalid"
    ratio = width / height
    if ratio >= HORIZONTAL_ASPECT_RATIO_THRESHOLD:
        return "horizontal_strip"
    elif ratio <= VERTICAL_ASPECT_RATIO_THRESHOLD:
        return "vertical_strip"
    return "normal"


__all__ = [
    "clamp_duration",
    "is_background_layer",
    "classify_aspect_ratio",
    "MIN_DURATION",
    "MAX_DURATION",
    "SCRIPTING_MODULE_NAME",
]
