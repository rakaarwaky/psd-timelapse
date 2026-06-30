"""
Module: estimate_duration.py

Tujuan:
    Layer list + FPS → Total video duration in seconds/frames

Masalah:
    Each layer has different complexity; simple layers need fewer frames than complex ones

Solusi:
    Estimates total duration from layer count, complexity scores, and FPS setting
"""

from __future__ import annotations

from ..scripting_protocol import (
    BRUSH_DURATION,
    DRAG_DURATION,
    HOLD_DURATION,
    INTRO_DURATION,
    OUTRO_DURATION,
    SequencingStrategy,
)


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
