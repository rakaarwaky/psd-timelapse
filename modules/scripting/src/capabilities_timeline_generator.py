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

from typing import TYPE_CHECKING, Any, Dict

from .taxonomy_scripting_vo import RevealStyleVO

ScriptDirectorConfig = Dict[str, Any]

if TYPE_CHECKING:
    from ..scripting_protocol import (
        SequencingStrategy,
    )
    from ..scripting_protocol import (
        SequencingStrategy as SeqStrat,
    )
    from ..scripting_protocol import (
        Timeline as TimelineEntity,
    )
    from ..scripting_protocol import (
        VisualLayer as LayerEntity,
    )


def create_timeline(
    layers: list[LayerEntity],
    strategy: SequencingStrategy | None = None,
    config: ScriptDirectorConfig | None = None,
) -> TimelineEntity:
    """
    Factory: Generate timeline from layers with specified strategy.

    Args:
        layers: List of LayerEntity objects to animate
        strategy: Sequencing strategy (SEQUENTIAL, PARALLEL, STAGGERED)
        config: Optional configuration overrides

    Returns:
        Populated Timeline with actions

    Example:
        timeline = create_timeline(world.scene.layers, SequencingStrategy.STAGGERED)
    """
    from .capabilities_layer_classifier import classify_layer
    from ..scripting_protocol import (
        SequencingStrategy as SeqStratImpl,
    )
    from ..scripting_protocol import plan_timeline

    if strategy is None:
        strategy = SeqStratImpl.STAGGERED

    return plan_timeline(layers, classify_layer, strategy)
