"""
Module: interpolate_linear.py

Tujuan:
    Start + end + t → Linearly interpolated position

Masalah:
    Simple linear interpolation for properties that don't need easing

Solusi:
    Computes linear interpolation: result = start + (end - start) × t for scalars and 2D points
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)


def _lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between two values."""
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
    """
    Pure Linear Interpolation (Lerp) between start and end.

    Args:
        start: Starting Vector2.
        end: Ending Vector2.
        t: Normalized progress (0.0 to 1.0).

    Returns:
        Interpolated Vector2 position.
    """
    x = _lerp(start.x, end.x, t)
    y = _lerp(start.y, end.y, t)
    return Vector2(x, y)
