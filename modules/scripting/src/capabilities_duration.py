"""
Duration Calculation Module

Combines: action_duration, duration_calculator, duration_estimator, start_time_calculator

Responsibilities:
- Action type → Duration lookup
- Layer complexity → Adaptive duration calculation
- Layer list → Total duration estimation
- Strategy → Start time calculation
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..scripting_protocol import (
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    MAX_DURATION,
    MIN_DURATION,
    OUTRO_DURATION,
    RevealStyle as ActionType,
    SequencingStrategy,
)

if TYPE_CHECKING:
    from ..scripting_protocol import LayerEntity


# --- Action Duration ---


def get_duration_for_action(action_type: ActionType) -> float:
    """Get animation duration for action type."""
    if action_type == ActionType.DRAG:
        return DRAG_DURATION
    elif action_type == ActionType.BRUSH:
        return BRUSH_DURATION
    return FADE_DURATION


# --- Duration Calculator ---


def calculate_duration(
    layer: LayerEntity, canvas_width: int, canvas_height: int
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
    layer_area = layer.bounds.width * layer.bounds.height
    canvas_area = canvas_width * canvas_height

    if canvas_area == 0:
        return MIN_DURATION

    ratio = min(1.0, layer_area / canvas_area)  # Clamp to 1.0 max
    duration = MIN_DURATION + (ratio * (MAX_DURATION - MIN_DURATION))

    return round(duration, 2)


# --- Duration Estimator ---


def estimate_duration(layer_count: int, strategy: SequencingStrategy) -> float:
    """Estimate total animation duration based on layer count."""
    avg_duration = (DRAG_DURATION + BRUSH_DURATION) / 2

    if strategy == SequencingStrategy.PARALLEL:
        return INTRO_DURATION + avg_duration + OUTRO_DURATION
    else:
        return (
            INTRO_DURATION
            + layer_count * (avg_duration + HOLD_DURATION)
            + OUTRO_DURATION
        )


# --- Start Time Calculator ---


def calculate_start_time(
    strategy: SequencingStrategy, current_time: float, intro_duration: float
) -> float:
    """Calculate start time based on strategy."""
    if strategy == SequencingStrategy.PARALLEL:
        return intro_duration
    return current_time
