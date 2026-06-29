"""
Module: create_smart_timeline.py

Tujuan:
    Layer analysis + camera strategy → Smart Timeline with camera-aware timing

Masalah:
    Basic timeline ignores camera movement effects; zoom transitions need extra time

Solusi:
    Creates timeline that accounts for camera zoom/pan duration, adds extra frames for camera transitions
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..scripting_protocol import (
        LayerEntity,
    )
    from ..scripting_protocol import (
        Timeline as TimelineEntity,
    )


def create_smart_timeline(
    layers: list[LayerEntity],
    canvas_width: int,
    canvas_height: int,
    exclude_bottom_layer: bool = True,
) -> TimelineEntity:
    """
    Orchestrate smart timeline creation.

    Injects LayerAnalyzer into SmartPlanner.

    Args:
        layers: List of LayerEntity objects to animate.
        canvas_width: Canvas width for duration calculation.
        canvas_height: Canvas height for duration calculation.
        exclude_bottom_layer: If True, do not animate the bottom-most layer.
    """
    from src.core._02_capabilities._01_scripting._01_analysis.layer_analyzer import (
        analyze_layer,
    )
    from src.core._02_capabilities._01_scripting._02_planning.plan_smart_timeline import (
        plan_smart_timeline,
    )

    return plan_smart_timeline(
        layers=layers,
        analyze_fn=analyze_layer,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        exclude_bottom_layer=exclude_bottom_layer,
    )
