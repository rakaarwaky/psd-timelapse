
# ============================================================
# SECTION: contract_animate_brush_protocol
# ============================================================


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



# ============================================================
# SECTION: contract_animate_drag_protocol
# ============================================================


from typing import Any

from src.core._01_taxonomy._01_value_objects._09_animation.animator_constants import (
    ANIMATOR_MODULE_NAME,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction,
)
from src.core._01_taxonomy._05_contracts._03_protocols.animate_drag_protocol import (
    AnimateDragProtocol,
)


def animate_drag(*args: Any, **kwargs: Any) -> list[TimelineAction]:
    """
    Translates a drag intent into a series of frame-by-frame TimelineActions.
    Returns a concrete list of actions to append to the project timeline.
    """
    # Placeholder implementation: Returns a single action representing a drag movement
    layer_id = kwargs.get("layer_id", "unknown_layer")
    duration = kwargs.get("duration", 1.0)

    action = TimelineAction(
        id=f"drag_move_{layer_id}",
        target_id=layer_id,
        component_type="transform",
        start_time=0.0,
        end_time=duration,
        properties={"position_x": 100, "position_y": 100},
        actor=ANIMATOR_MODULE_NAME,
    )

    return [action]


_assert_animate_drag: AnimateDragProtocol = animate_drag



# ============================================================
# SECTION: contract_generate_drag_path_protocol
# ============================================================


from typing import Any

from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Vector2,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.animation_path_value import (
    AnimationPath,
)
from src.core._01_taxonomy._05_contracts._03_protocols.generate_drag_path_protocol import (
    GenerateDragPathProtocol,
)


def generate_drag_path(
    target_position: Vector2,
    viewport_width: int,
    viewport_height: int,
    direction: str = "auto",
    duration: float = 0.8,
    **kwargs: Any,
) -> AnimationPath:
    """
    Generates an explicit AnimationPath towards the provided target position.
    """
    # Simulate a starting point (often center or edge depending on direction heuristics)
    start_x = viewport_width / 2.0
    start_y = viewport_height

    if direction == "left":
        start_x = viewport_width
        start_y = target_position.y
    elif direction == "right":
        start_x = 0
        start_y = target_position.y

    start_pos = Vector2(start_x, start_y)
    distance = start_pos.distance_to(target_position)

    # Very straight path for simplicity
    waypoints = [start_pos, target_position]

    return AnimationPath(waypoints=waypoints, length=distance, is_closed=False)


_assert_generate_drag_path: GenerateDragPathProtocol = generate_drag_path

