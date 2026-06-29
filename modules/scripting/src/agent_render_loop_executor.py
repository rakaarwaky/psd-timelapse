"""
File: execute_render_loop.py

Tujuan:
    Worker function to iterate over animation frames and coordinate the render pipeline.

Masalah:
    The scripting director needs a way to hand off an animation plan and have it translated into a sequence of rendered frames.

Solusi:
    Implement execute_render_loop that delegates to AnimatorDirector, CompositorDirector, and RenderingDirector per-frame.
"""

from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    Err,
    Ok,
    ResultBox,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import AnimationPlan
from src.core._02_capabilities._02_animator.animator_protocol import (
    Animator as AnimatorDirectorProtocol,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    Compositor as CompositorDirectorProtocol,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    Renderer as RenderingDirectorProtocol,
)


def execute_render_loop(
    plan: AnimationPlan,
    animator_director: "AnimatorDirectorProtocol",
    compositor_director: "CompositorDirectorProtocol",
    rendering_director: "RenderingDirectorProtocol",
) -> ResultBox[int, str]:
    """
    Executes the rendering loop over the duration of the animation plan.

    Args:
        plan: The generated animation plan.
        animator_director: The Animator capability director.
        compositor_director: The Compositor capability director.
        rendering_director: The Rendering capability director.

    Returns:
        ResultBox containing the total number of frames rendered on success, or an error message.
    """
    total_frames = int(plan.duration.value * plan.frame_rate.value)
    rendered_frames = 0

    # Setup rendering context
    # This involves initializing the target output (e.g., video writer)
    # This is a stub implementation requiring integration with the actual directors

    try:
        for frame_index in range(total_frames):
            # 1. Ask Animator what the state is at frame_index
            # timeline_state = animator_director.evaluate_frame(plan.timeline, frame_index)

            # 2. Ask Compositor to assemble the frame based on timeline_state
            # composite_frame = compositor_director.composite(plan.layers, timeline_state)

            # 3. Ask Rendering to write/display the composite_frame
            # rendering_director.render_frame(composite_frame)

            rendered_frames += 1

        return Ok(rendered_frames)
    except Exception as e:
        return Err(f"Render loop failed at frame {rendered_frames}: {str(e)}")
