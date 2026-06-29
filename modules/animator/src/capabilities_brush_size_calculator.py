"""
Module: calculate_brush_size.py

Tujuan:
    Layer dimensions + canvas area → Appropriate brush size in pixels

Masalah:
    Brush size must scale with layer size; too small = slow reveal, too large = coarse reveal

Solusi:
    Computes brush radius from layer area ratio: larger layers get larger brushes, clamped to min/max
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    Rect2D,
)


def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float:
    """
    Calculate brush size.
    Rule: min(width, height) * 1.2 to ensure precision reveal without massive overshoot.
    """
    if override_size > 0:
        return override_size

    w = layer_bounds.width
    h = layer_bounds.height

    # Precision logic: Use smaller dimension to avoid "blob" effect on long rectangles
    return min(w, h) * 1.2
