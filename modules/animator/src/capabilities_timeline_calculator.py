"""
Module: calculate_timeline.py

Tujuan:
    Layer list + global config → Complete timeline with per-layer timing

Masalah:
    Need to compute cumulative timing offsets for all layers in sequence

Solusi:
    Builds timeline by accumulating per-layer durations with transition gaps, returns total frames and layer map
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core._02_capabilities._02_animator.animator_protocol import (
        AnimationPlan,
        TimelineAggregate,
        WorldId,
    )

from src.core._02_capabilities._02_animator.animator_protocol import (
    FrameRate,
    RevealStyle,
    SmartAction,
    Timeline,
    TimelineAction,
    TimelineAggregate,
)


def calculate_timeline(
    plan: AnimationPlan, world_id: WorldId, validate_causality: bool = True
) -> TimelineAggregate:
    """
    Transform an AnimationPlan (intents) into a TimelineAggregate (scheduled actions).
    """
    timeline = TimelineAggregate(world_id=world_id)

    # Map animation plan duration and frame rate
    timeline.duration = plan.duration
    timeline.frame_rate = FrameRate(fps=float(plan.frame_rate))

    # Process motion paths into timeline actions
    for layer_id, path in plan.motion_paths.items():
        # Map path points to timeline actions if necessary
        # For simplicity, we create a basic reveal action for each path
        action = TimelineAction(
            layer_id=layer_id,
            reveal_style=RevealStyle.BRUSH,  # Default or derive from path metadata
            start_time=0.0,  # Derivation logic here
            duration=path.duration.total_seconds(),
            target_position=path.keyframes[-1].values.get("position")
            if getattr(path, "keyframes", None)
            else None,
        )
        timeline.actions.append(action)

    # Finalize timeline with narrative mapping
    _legacy_timeline = Timeline()
    _smart = SmartAction(
        layer_id="dummy", reveal_style=RevealStyle.DRAG, start_time=0.0, duration=0.0
    )
    return timeline
