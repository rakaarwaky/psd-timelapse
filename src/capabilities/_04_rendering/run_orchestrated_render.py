"""
Module: run_orchestrated_render.py

Tujuan:
    Orchestration plan → Executed render with coordination

Masalah:
    Multi-stage rendering needs coordinated execution with error handling

Solusi:
    Runs the full orchestrated render plan with stage-by-stage execution and error recovery
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.infrastructure._05_filesystem.protocols import (
        AnimatorProtocol,
        CompositorProtocol,
    )

    from ..rendering_protocol import ProducerConfig, VideoPort
    from ..rendering_protocol import (
        WorldAggregate as WorldEntity,
    )


def run_orchestrated_render(  # noqa: PLR0913
    animator: AnimatorProtocol,
    compositor: CompositorProtocol,
    video_port: VideoPort,
    world: WorldEntity,
    timeline: Any,
    config: ProducerConfig,
) -> str:
    """
    Pure Orchestration Loop (Directly coordinates modules).

    This replaces DirectorEngine's strategy pattern with direct coordination
    when protocols are provided.

    Args:
        animator: Animator protocol implementation
        compositor: Compositor protocol implementation
        video_port: Video output port
        world: Loaded world entity
        timeline: Generated timeline entity
        config: Producer configuration

    Returns:
        Path to output video file
    """
    # 1. Initialization
    # Initialize Animator with layers
    layers = list(world.scene.calculate_iterate_visible())
    animator.calculate_initialize_layers(layers)

    # Initialize Video Port
    video_port.initialize(config.output_path, config.width, config.height, config.fps)

    # 2. Render Loop
    # Define layer finder for compositor
    def find_layer(layer_id: str) -> Any:
        """Simple lookup from world."""
        for layer in world.scene.calculate_iterate_visible():
            if layer.id == layer_id:
                return layer
        return None

    # Iterate frames
    for _frame_idx, time in timeline.iterate_frames(config.fps):
        # A. Prepare Frame
        animator.reset_frame_state()

        # B. Update Animation State
        active_actions = timeline.get_actions_at(time)
        for action in active_actions:
            duration = action.end_time - action.start_time
            progress = 0.0
            if duration > 0:
                progress = (time - action.start_time) / duration
                progress = max(0.0, min(1.0, progress))

            animator.update(action, progress)

        # C. Compose Frame
        # Pass blind state to compositor
        layer_states = animator.layer_states
        image = compositor.compose_frame(layer_states, find_layer)

        # D. Write Frame
        video_port.add_frame(image)

    # 3. Finalize
    video_port.finalize()
    return config.output_path
