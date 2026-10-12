"""Animator-local easing curves built on the shared taxonomy silk ease."""

import math


def natural_arc(progress: float) -> float:
    """Compute asymmetric arc deflection amplitude along flight progress."""
    clamped = min(max(progress, 0.0), 1.0)
    return math.sin(math.pi * clamped) * (1.0 + 0.3 * math.sin(math.pi * clamped))


__all__ = ["natural_arc"]
