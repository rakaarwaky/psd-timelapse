"""
Module: calculate_duration.py

Tujuan:
    Layer complexity + FPS → Duration in frames for a single layer

Masalah:
    Each layer has different visual weight; uniform duration produces unnatural pacing

Solusi:
    Computes per-layer duration from pixel count, complexity score, and FPS setting
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..scripting_protocol import LayerEntity


def calculate_duration(
    layer: "LayerEntity", canvas_width: int, canvas_height: int
) -> float:
    """
    Calculate adaptive animation duration based on layer size.

    Formula: duration = MIN + (ratio * (MAX - MIN))
    Range: 2-6 seconds

    Args:
        layer: LayerEntity to calculate duration for.
        canvas_width: Total canvas width.
        canvas_height: Total canvas height.

    Returns:
        Duration in seconds (2.0 - 6.0).
    """
    # Lazy import to avoid circular dependency:
    # scripting_protocol → __init__ → calculate_duration → scripting_protocol
    from ..scripting_protocol import MAX_DURATION, MIN_DURATION

    layer_area = layer.bounds.width * layer.bounds.height
    canvas_area = canvas_width * canvas_height

    if canvas_area == 0:
        return MIN_DURATION

    ratio = min(1.0, layer_area / canvas_area)  # Clamp to 1.0 max
    duration = MIN_DURATION + (ratio * (MAX_DURATION - MIN_DURATION))

    return round(duration, 2)
