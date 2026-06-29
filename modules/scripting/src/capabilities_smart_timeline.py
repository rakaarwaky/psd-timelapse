"""
Smart Timeline Module

Combines: smart_timeline_from_world, smart_timeline_generator, smart_timeline_planner

Responsibilities:
- World-aware timeline planning with camera integration
- Camera-aware timeline creation with zoom/pan duration
- Adaptive timeline planning with alternating animations
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from .capabilities_layer_analysis import get_path_direction
from .capabilities_action_operations import get_alternating_action_type
from ..scripting_protocol import (
    LayerAnalysis,
    LayerEntity,
    TimelineEntity,
    sort_layers_by_z_index,
    WorldAggregate as WorldEntity,
    Timeline as TimelineType,
)

if TYPE_CHECKING:
    pass

# Type alias for analyzer function signature
AnalyzeFn = Callable[[LayerEntity, int, int], LayerAnalysis]


# --- Smart Timeline from World ---


def plan_smart_timeline_from_world(
    world: WorldEntity, analyze_fn: AnalyzeFn, gap_seconds: float = 0.5
) -> TimelineType:
    """
    Convenience function to plan timeline from WorldEntity.

    Args:
        world: WorldEntity containing scene and layers.
        gap_seconds: Gap between layer animations.

    Returns:
        Timeline with intelligently planned actions.
    """
    from .capabilities_smart_timeline_planner import plan_smart_timeline

    all_layers = list(world.scene.calculate_iterate_all())
    return plan_smart_timeline(
        layers=all_layers,
        analyze_fn=analyze_fn,
        canvas_width=world.width,
        canvas_height=world.height,
        gap_seconds=gap_seconds,
        exclude_bottom_layer=True,
    )


# --- Smart Timeline Generator ---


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
    from .capabilities_layer_analyzer import analyze_layer
    from .capabilities_smart_timeline_planner import plan_smart_timeline

    return plan_smart_timeline(
        layers=layers,
        analyze_fn=analyze_layer,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        exclude_bottom_layer=exclude_bottom_layer,
    )


# --- Smart Timeline Planner ---


def plan_smart_timeline(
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
