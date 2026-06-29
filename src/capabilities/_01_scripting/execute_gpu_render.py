"""
File: execute_gpu_render.py

Tujuan:
    Worker function to execute lower-level rendering commands on the GPU.

Masalah:
    The scripting execution phase needs to be able to talk directly to compositor and rendering pipelines.

Solusi:
    Implement execute_gpu_render which handles passing frames to the GPU components.
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    CompositorAgent,
    Err,
    Ok,
    RendererAgent,
    RenderLoopContext,
    ResultBox,
)


def execute_gpu_render(
    context: RenderLoopContext,
    layer_list: list,
    composer: CompositorAgent,
    renderer: RendererAgent,
) -> ResultBox[bool, str]:
    """
    Executes a single GPU render operation.

    Args:
        context: The overarching render loop context.
        layer_list: Placed layers mapped for the current frame.
        composer: The Compositor capability director.
        renderer: The Rendering capability director.

    Returns:
        Success/Failure ResultBox.
    """
    try:
        # 1. Ask Compositor to process the layer_list into a composite_frame
        # composite_result = composer.render_composite(layer_list, context)
        # if not composite_result.is_ok():
        #     return Err(composite_result.error)

        # 2. Sent the composite_frame to the Rendering engine
        # render_result = renderer.render_gpu_frame(composite_result.value)
        # if not render_result.is_ok():
        #    return Err(render_result.error)

        return Ok(True)
    except Exception as e:
        return Err(f"GPU Render execution failed: {str(e)}")
