"""
Module: plan_smart_timeline_from_world.py

Tujuan:
    WorldEntity + layers → Smart timeline with world-aware camera integration

Masalah:
    Timeline planning in isolation misses world-space camera movement requirements

Solusi:
    Plans timeline with world coordinate awareness, integrates camera movement time into layer durations
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core._02_capabilities._01_scripting._02_planning.plan_smart_timeline import (
    AnalyzeFn,
    plan_smart_timeline,
)

from ..scripting_protocol import (
    Timeline as TimelineEntity,
)
from ..scripting_protocol import (
    WorldAggregate as WorldEntity,
)

if TYPE_CHECKING:
    pass


def plan_smart_timeline_from_world(
    world: WorldEntity, analyze_fn: AnalyzeFn, gap_seconds: float = 0.5
) -> TimelineEntity:
    """
    Convenience function to plan timeline from WorldEntity.

    Args:
        world: WorldEntity containing scene and layers.
        gap_seconds: Gap between layer animations.

    Returns:
        Timeline with intelligently planned actions.
    """
    all_layers = list(world.scene.calculate_iterate_all())
    return plan_smart_timeline(
        layers=all_layers,
        analyze_fn=analyze_fn,
        canvas_width=world.width,
        canvas_height=world.height,
        gap_seconds=gap_seconds,
        exclude_bottom_layer=True,
    )
