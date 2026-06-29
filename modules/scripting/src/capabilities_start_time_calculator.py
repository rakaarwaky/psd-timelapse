"""
Module: calculate_start_time.py

Tujuan:
    Previous layer end time + transition config → Next layer start time

Masalah:
    Layer transitions need configurable overlap or gap timing

Solusi:
    Computes start time with configurable overlap/gap between consecutive layers
"""

from __future__ import annotations

from ..scripting_protocol import (
    SequencingStrategy,
)


def calculate_start_time(
    strategy: SequencingStrategy, current_time: float, intro_duration: float
) -> float:
    """Calculate start time based on strategy."""
    if strategy == SequencingStrategy.PARALLEL:
        return intro_duration
    return current_time
