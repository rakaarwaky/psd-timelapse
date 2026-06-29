"""
File: animate_brush_protocol.py

Tujuan:
    Provides a concrete brush animation logic implementation matching AnimateBrushProtocol.

Masalah:
    The Animator needs to execute cursor painting actions over time, translating
    brush states into a sequence of TimelineActions.

Solusi:
    Implement animate_brush replacing the stub.
"""

from typing import Any

from src.core._01_taxonomy._01_value_objects._09_animation.animator_constants import (
    ANIMATOR_MODULE_NAME,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction,
)
from src.core._01_taxonomy._05_contracts._03_protocols.animate_brush_protocol import (
    AnimateBrushProtocol,
)


def animate_brush(*args: Any, **kwargs: Any) -> list[TimelineAction]:
    """
    Translates a brush sequence intent into a series of frame-by-frame TimelineActions.
    Returns a concrete list of actions to append to the project timeline.
    """
    # Placeholder implementation: Returns a single action representing a brush stroke
    layer_id = kwargs.get("layer_id", "unknown_layer")
    duration = kwargs.get("duration", 1.0)

    action = TimelineAction(
        id=f"brush_stroke_{layer_id}",
        target_id=layer_id,
        component_type="brush",
        start_time=0.0,
        end_time=duration,
        properties={"opacity": 1.0},
        actor=ANIMATOR_MODULE_NAME,
    )

    return [action]


_assert_animate_brush: AnimateBrushProtocol = animate_brush
