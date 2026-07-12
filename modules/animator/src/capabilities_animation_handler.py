# PURPOSE: Animation protocol implementation (capabilities layer).
#
# Implements animation brush/drag/path generation logic.

from collections.abc import Sequence

from modules.shared.src.common.taxonomy_common_vo import AnimationPath, BrushState, CountVO, DragState, ScalarVO, Vector2
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import DirectionVO
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineAction
from modules.shared.src.animator.taxonomy_animator_domain_vo import ANIMATOR_MODULE_NAME
from modules.shared.src.animator.contract_animation_protocol import AnimationProtocol

# ============================================================
# SECTION: contract_animate_brush_protocol
# ============================================================


class AnimationProtocolImpl(AnimationProtocol):
    @staticmethod
    def animate_brush(state: BrushState, progress: ScalarVO) -> Sequence[TimelineAction]:
        """
        Translates a brush sequence intent into a series of frame-by-frame TimelineActions.
        Returns a concrete list of actions to append to the project timeline.
        """
        # Placeholder implementation: Returns a single action representing a brush stroke
        layer_id = state.layer_id if hasattr(state, "layer_id") else "unknown_layer"
        duration = progress.value if hasattr(progress, "value") else 1.0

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

    @staticmethod
    def animate_drag(
        state: DragState,
        target_pos: Vector2,
        eased_progress: ScalarVO,
        raw_progress: ScalarVO,
        viewport_width: CountVO,
        viewport_height: CountVO,
        direction: DirectionVO = DirectionVO(value="auto"),
    ) -> Sequence[TimelineAction]:
        """
        Translates a drag intent into a series of frame-by-frame TimelineActions.
        Returns a concrete list of actions to append to the project timeline.
        """
        # Placeholder implementation: Returns a single action representing a drag movement
        layer_id = state.layer_id if hasattr(state, "layer_id") else "unknown_layer"
        duration = eased_progress.value if hasattr(eased_progress, "value") else 1.0

        action = TimelineAction(
            id=f"drag_move_{layer_id}",
            target_id=layer_id,
            component_type="transform",
            start_time=0.0,
            end_time=duration,
            properties={"position_x": target_pos.x, "position_y": target_pos.y},
            actor=ANIMATOR_MODULE_NAME,
        )

        return [action]

    @staticmethod
    def generate_drag_path(
        target_position: Vector2,
        viewport_width: CountVO,
        viewport_height: CountVO,
        direction: DirectionVO = DirectionVO(value="auto"),
        duration: ScalarVO = ScalarVO(value=0.8),
    ) -> AnimationPath:
        """
        Generates an explicit AnimationPath towards the provided target position.
        """
        # Simulate a starting point (often center or edge depending on direction heuristics)
        vw = viewport_width.value if hasattr(viewport_width, "value") else viewport_width
        vh = viewport_height.value if hasattr(viewport_height, "value") else viewport_height
        direction_value = direction.value if hasattr(direction, "value") else direction
        start_x = vw / 2.0
        start_y = vh

        if direction_value == "left":
            start_x = vw
            start_y = target_position.y
        elif direction_value == "right":
            start_x = 0
            start_y = target_position.y

        start_pos = Vector2(start_x, start_y)
        distance = start_pos.distance_to(target_position)

        # Very straight path for simplicity
        waypoints = [start_pos, target_position]

        return AnimationPath(waypoints=waypoints, length=distance, is_closed=False)


animate_brush = AnimationProtocolImpl.animate_brush
animate_drag = AnimationProtocolImpl.animate_drag
generate_drag_path = AnimationProtocolImpl.generate_drag_path
