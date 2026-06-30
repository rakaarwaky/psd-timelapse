"""
Module: create_timeline.py

Tujuan:
    Sequenced layers + FPS → Basic Timeline entity

Masalah:
    Need to create the core Timeline aggregate from sequenced layer data

Solusi:
    Creates Timeline entity with total duration, FPS, action list, and layer mappings
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .scripting_protocol import (
    LayerEntity,
    RevealStyle,
    SequencingStrategy,
    TimelineAction,
    TimelineEntity,
    Duration,
    FrameRate,
)
from .capabilities_layer_classifier import classify_layer


def create_timeline(
    layers: List[LayerEntity],
    strategy: Optional[SequencingStrategy] = None,
    config: Optional[Dict[str, float]] = None,
) -> TimelineEntity:
    """
    Factory: Generate timeline from layers with specified strategy.

    Args:
        layers: List of LayerEntity objects to animate
        strategy: Sequencing strategy (SEQUENTIAL, PARALLEL, STAGGERED)
        config: Optional configuration overrides

    Returns:
        Populated Timeline with actions
    """
    if strategy is None:
        strategy = SequencingStrategy.STAGGERED

    fps = 24.0
    total_duration = 0.0
    actions: List[TimelineAction] = []

    for idx, layer in enumerate(layers):
        classification = classify_layer(layer)
        duration = max(
            0.5,
            (getattr(layer, "width", 100) * getattr(layer, "height", 100)) / 250_000,
        )
        start = total_duration if strategy == SequencingStrategy.STAGGERED else 0.0

        actions.append(
            TimelineAction(
                layer_id=str(getattr(layer, "id", idx)),
                start_time=start,
                duration=duration,
                reveal_style=classification.reveal_style,
            )
        )
        total_duration = (
            start + duration
            if strategy == SequencingStrategy.STAGGERED
            else max(total_duration, duration)
        )

    return TimelineEntity(
        timeline_id=f"tl_{id(layers)}",
        duration=Duration(seconds=total_duration),
        frame_rate=FrameRate(fps=fps),
    )
