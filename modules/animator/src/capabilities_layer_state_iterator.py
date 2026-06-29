"""
Module: iterate_layer_states.py

Tujuan:
    Timeline + frame range → Iterator of per-frame LayerAnimStates

Masalah:
    Need to efficiently iterate animation states across a frame range for batch processing

Solusi:
    Generator that yields LayerAnimState for each frame in range, with lazy evaluation and caching
"""

from collections.abc import Iterator
from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimatorProtocol,
    LayerAnimState,
    LayerEntity,
    RenderFrame,
)


def iterate_layer_states(
    layer: LayerEntity,
    timeline_info: dict[str, Any],
    controller: AnimatorProtocol,
) -> Iterator[RenderFrame]:
    """
    Yields RenderFrame for each frame - pure generator, NO I/O.

    Args:
        layer: Layer entity to animate
        timeline_info: dict with start_frame, end_frame, total_frames, action
        controller: Animation controller (injected, follows Orchestration Pattern)

    Yields:
        RenderFrame for each frame in the timeline with state but NO image.
    """

    start_frame = timeline_info.get("start_frame", 0)
    end_frame = timeline_info.get("end_frame", 100)
    total_frames = timeline_info.get("total_frames", 100)
    action = timeline_info.get("action")
    duration_frames = end_frame - start_frame

    # Controller is already initialized by caller (orchestrator)
    # Track last active frame for hold detection
    last_active_state: LayerAnimState | None = None

    for frame in range(total_frames):
        if frame < start_frame:
            yield RenderFrame(
                frame_number=frame,
                layer_id=layer.id,
                state=None,
                image=None,
                frame_type="blank",
            )
            continue

        # Calculate animation progress
        progress = 0.0
        if action and duration_frames > 0:
            raw_progress = (frame - start_frame) / duration_frames
            progress = max(0.0, min(1.0, raw_progress))
            controller.update(action, progress)

        state = controller.get_layer_state(layer.id)

        if frame > end_frame:
            yield RenderFrame(
                frame_number=frame,
                layer_id=layer.id,
                state=last_active_state or state,
                image=None,
                frame_type="hold",
            )
        else:
            last_active_state = state
            yield RenderFrame(
                frame_number=frame,
                layer_id=layer.id,
                state=state,
                image=None,
                frame_type="active",
            )
