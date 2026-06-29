"""
Module: plan_smart_timeline.py

Tujuan:
    Analysis results → Smart timeline with adaptive timing

Masalah:
    Fixed timing ignores content-aware pacing; complex layers need longer reveal

Solusi:
    Adaptive planner that adjusts duration per layer based on visual complexity and action type
"""

from __future__ import annotations

from collections.abc import Callable

from src.core._02_capabilities._01_scripting._02_planning.get_alternating_action_type import (
    get_alternating_action_type,
)
from src.core._02_capabilities._01_scripting._02_planning.get_path_direction import (
    get_path_direction,
)
from src.core._02_capabilities._01_scripting._02_planning.sort_layers_by_z_index import (
    sort_layers_by_z_index,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    LayerAnalysis,
    LayerEntity,
    TimelineEntity,
)

# Type alias for analyzer function signature
AnalyzeFn = Callable[[LayerEntity, int, int], LayerAnalysis]


def plan_smart_timeline(  # noqa: PLR0913
    layers: list[LayerEntity],
    analyze_fn: AnalyzeFn,
    canvas_width: int,
    canvas_height: int,
    gap_seconds: float = 0.5,
    exclude_bottom_layer: bool = True,
) -> TimelineEntity:
    """
    Create smart timeline with alternating animations.

    Args:
        layers: List of LayerEntity objects.
        canvas_width: Canvas width for duration calculation.
        canvas_height: Canvas height for duration calculation.
        gap_seconds: Gap between layer animations.
        exclude_bottom_layer: If True, do not animate the bottom-most layer.

    Returns:
        TimelineEntity with intelligently planned actions.
    """

    from ..scripting_protocol import (
        BrushPathType,
        Duration,
        SmartAction,
        TimelineEntity,
        WorldId,
    )
    from ..scripting_protocol import (
        RevealStyle as ActionType,
    )

    # Create timeline with a mock world_id
    timeline = TimelineEntity(world_id=WorldId("mock_world"))

    # Sort by z_index (bottom first)
    sorted_layers = sort_layers_by_z_index(layers)

    # Filter out groups (animate only leaf layers or treat groups as units)
    animatable_layers = [layer for layer in sorted_layers if not layer.is_group]

    # Exclude bottom layer (Task 4)
    if exclude_bottom_layer and animatable_layers:
        # The first layer in sorted list is the bottom one
        # We assume this is the background/product base
        print(f"Skipping animation for bottom layer: {animatable_layers[0].id}")
        animatable_layers = animatable_layers[1:]

    current_time = 0.0

    for idx, layer in enumerate(animatable_layers):
        # Skip invisible layers
        if not layer.visible:
            continue

        # Analyze layer
        analysis = analyze_fn(layer, canvas_width, canvas_height)

        # Get alternating animation type
        action_type = get_alternating_action_type(idx)

        # Determine path direction
        path_direction = get_path_direction(analysis.orientation, action_type)

        # Calculate target position (center of layer)
        target_pos = layer.position

        if action_type == ActionType.BRUSH:
            # Enforcing straight path only (User Request)
            brush_type = BrushPathType.STRAIGHT
        else:
            brush_type = BrushPathType.STRAIGHT

        # Create action
        action = SmartAction(
            layer_id=str(layer.id),
            reveal_style=action_type,
            start_time=current_time,
            duration=analysis.duration,
            target_position=target_pos,
            path_direction=path_direction,
            analysis=analysis.to_dict(),
            brush_path_type=brush_type.value,
        )

        timeline.actions.append(action)

        # Move to next layer's start time
        current_time += analysis.duration + gap_seconds

    # Finalize timeline duration
    object.__setattr__(timeline, "duration", Duration(seconds=current_time))
    return timeline
