"""Shared silk-ease curve used by Animator path capabilities."""

LOW_CONTROL = 0.45
HIGH_CONTROL = 0.15
RETURN_LOW_CONTROL = 0.05
RETURN_HIGH_CONTROL = 1.0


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
    for _ in range(16):
        midpoint = (low + high) / 2.0
        x = cubic_bezier_axis(midpoint, LOW_CONTROL, HIGH_CONTROL)
        if x < clamped:
            low = midpoint
        else:
            high = midpoint
    return cubic_bezier_axis(
        (low + high) / 2.0, RETURN_LOW_CONTROL, RETURN_HIGH_CONTROL
    )


__all__ = ["cubic_bezier_axis", "silk_ease"]
