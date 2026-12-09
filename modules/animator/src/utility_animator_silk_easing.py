"""Shared silk easing curve for animation and camera framing (AES401 migration).

These functions compute a value from constants; they own no state and sit in
the utility layer so Animator capabilities and Compositor utilities can share
the exact same curve without importing taxonomy behavior (X-A1, D3 first cut).
"""

from __future__ import annotations

import math

# Tuning constants for the shared silk-ease curve. Owned here so the shared
# utility layer stays dependency-free on any feature crate.
SILK_EASE_BISECTION_ITERATIONS: int = 16
SILK_EASE_LOW_CONTROL: float = 0.45
SILK_EASE_HIGH_CONTROL: float = 0.15
SILK_EASE_RETURN_LOW_CONTROL: float = 0.05
SILK_EASE_RETURN_HIGH_CONTROL: float = 1.0


def cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
    """Evaluate one axis of a cubic bezier at parameter t."""
    inverse = 1.0 - t
    return 3.0 * inverse * inverse * t * p1 + 3.0 * inverse * t * t * p2 + t * t * t


def silk_ease(progress: float) -> float:
    """Map linear progress through the shared smooth in-out bezier ease."""
    clamped = min(max(progress, 0.0), 1.0)
    if clamped <= 0.0:
        return 0.0
    if clamped >= 1.0:
        return 1.0
    low, high = 0.0, 1.0
    for _ in range(SILK_EASE_BISECTION_ITERATIONS):
        midpoint = (low + high) / 2.0
        x = cubic_bezier_axis(midpoint, SILK_EASE_LOW_CONTROL, SILK_EASE_HIGH_CONTROL)
        if x < clamped:
            low = midpoint
        else:
            high = midpoint
    return cubic_bezier_axis(
        (low + high) / 2.0,
        SILK_EASE_RETURN_LOW_CONTROL,
        SILK_EASE_RETURN_HIGH_CONTROL,
    )


def natural_arc(progress: float) -> float:
    """Compute asymmetric arc deflection amplitude along flight progress."""
    clamped = min(max(progress, 0.0), 1.0)
    return math.sin(math.pi * clamped) * (1.0 + 0.3 * math.sin(math.pi * clamped))


__all__ = ["cubic_bezier_axis", "natural_arc", "silk_ease"]
