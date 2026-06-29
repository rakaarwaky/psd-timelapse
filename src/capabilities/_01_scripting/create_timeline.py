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
    from src.core._02_capabilities._01_scripting._01_analysis.layer_classifier import (
        classify_layer,
    )
    from src.core._02_capabilities._01_scripting._02_planning.plan_timeline import (
        plan_timeline,
    )

    if strategy is None:
        strategy = SeqStrat.STAGGERED  # type: ignore[assignment]

    # ORCHESTRATION: Inject Staff (Classifier) into Planner
    return plan_timeline(layers, classify_layer, strategy)  # type: ignore[arg-type]
