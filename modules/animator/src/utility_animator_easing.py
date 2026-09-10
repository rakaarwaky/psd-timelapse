"""Animator-local easing curves built on the shared taxonomy silk ease."""

import math


def back_ease_out(progress: float, overshoot: float = 1.1) -> float:
    """Map progress through a back-ease-out curve with subtle overshoot settling."""
    clamped = min(max(progress, 0.0), 1.0)
    p = clamped - 1.0
    return p * p * ((overshoot + 1.0) * p + overshoot) + 1.0


def natural_arc(progress: float) -> float:
    """Compute asymmetric arc deflection amplitude along flight progress."""
    clamped = min(max(progress, 0.0), 1.0)
    return math.sin(math.pi * clamped) * (1.0 + 0.3 * math.sin(math.pi * clamped))


__all__ = ["back_ease_out", "natural_arc"]
