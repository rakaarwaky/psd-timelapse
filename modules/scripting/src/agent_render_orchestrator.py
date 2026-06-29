"""
File: run_orchestrated_render.py

Tujuan:
    High-level worker orchestrating the full render workflow from Scripting to Rendering.

Masalah:
    A single entry point is needed to tie the planning phase (Scripting) to the execution phase.

Solusi:
    Implement run_orchestrated_render that takes an initial state, orchestrates the plan, and triggers the loop.
"""

from __future__ import annotations

from typing import Any

from ..scripting_protocol import (
    Err,
    Ok,
    ResultBox,
)


def run_orchestrated_render(
    psd_id: Any,
    scripting_director: Any,
    animator_director: Any,
    compositor_director: Any,
    rendering_director: Any,
) -> ResultBox:
    """
    Orchestrates the entire rendering process from parsing to final output.

    Args:
        psd_id: ID of the loaded PSD asset.
        scripting_director: The Scripting capability director.
        animator_director: The Animator capability director.
        compositor_director: The Compositor capability director.
        rendering_director: The Rendering capability director.

    Returns:
        Success/Failure ResultBox.
    """
    # 1. Planning Phase (Scripting)
    plan_result = scripting_director.parse_psd_to_script(psd_id=psd_id)
    if not plan_result.is_ok():
        return Err(f"Failed to generate animation plan: {plan_result.error}")

    plan = plan_result.value

    # 2. Execution Phase (Render Loop)
    from .agent_render_loop_orchestrator import execute_render_loop

    loop_result = execute_render_loop(
        plan=plan,
        animator_director=animator_director,
        compositor_director=compositor_director,
        rendering_director=rendering_director,
    )

    if not loop_result.is_ok():
        return Err(f"Render loop failed: {loop_result.error}")

    return Ok(True)
