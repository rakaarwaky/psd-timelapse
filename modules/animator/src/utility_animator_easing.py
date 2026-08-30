"""Shared silk-ease curve used by Animator path capabilities."""

from modules.shared.src.animator.taxonomy_animator_constant import (
    SILK_EASE_BISECTION_ITERATIONS,
    SILK_EASE_HIGH_CONTROL,
    SILK_EASE_LOW_CONTROL,
    SILK_EASE_RETURN_HIGH_CONTROL,
    SILK_EASE_RETURN_LOW_CONTROL,
)


def cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
    """Evaluate one axis of a cubic bezier at parameter t."""
    inverse = 1.0 - t
    return (
        3.0 * inverse * inverse * t * p1
        + 3.0 * inverse * t * t * p2
        + t * t * t
    )


def silk_ease(progress: float) -> float:
    """Map linear progress through a smooth in-out bezier ease."""
    clamped = min(max(progress, 0.0), 1.0)
    if clamped <= 0.0:
        return 0.0
    if clamped >= 1.0:
        return 1.0
    low, high = 0.0, 1.0
    for _ in range(SILK_EASE_BISECTION_ITERATIONS):
        midpoint = (low + high) / 2.0
        x = cubic_bezier_axis(
            midpoint, SILK_EASE_LOW_CONTROL, SILK_EASE_HIGH_CONTROL
        )
        if x < clamped:
            low = midpoint
        else:
            high = midpoint
    return cubic_bezier_axis(
        (low + high) / 2.0,
        SILK_EASE_RETURN_LOW_CONTROL,
        SILK_EASE_RETURN_HIGH_CONTROL,
    )


def back_ease_out(progress: float, overshoot: float = 1.1) -> float:
    """Map progress through a back-ease-out curve with subtle overshoot settling."""
    clamped = min(max(progress, 0.0), 1.0)
    p = clamped - 1.0
    return p * p * ((overshoot + 1.0) * p + overshoot) + 1.0


def natural_arc(progress: float) -> float:
    """Compute asymmetric arc deflection amplitude along flight progress."""
    import math

    clamped = min(max(progress, 0.0), 1.0)
    return math.sin(math.pi * clamped) * (1.0 + 0.3 * math.sin(math.pi * clamped))


__all__ = ["back_ease_out", "cubic_bezier_axis", "natural_arc", "silk_ease"]
