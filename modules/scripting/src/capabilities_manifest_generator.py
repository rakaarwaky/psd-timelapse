"""
Module: generate_manifest.py

Tujuan:
    Timeline + Actions + Config → Project manifest dictionary

Masalah:
    Render metadata must be captured in a structured manifest for reproducibility

Solusi:
    Generates manifest dict with layer sequence, timing, action parameters, and config snapshot
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    CompositorManifest,
    LayerManifest,
    TimelineEntity,
)


def generate_manifest(
    timeline: TimelineEntity, fps: int = 24, layer_names: dict[str, Any] | None = None
) -> CompositorManifest:
    """
    Generate compositor manifest from timeline.

    Args:
        timeline: Animation timeline with actions.
        fps: Frames per second.
        layer_names: Optional dict mapping layer_id -> layer_name.

    Returns:
        CompositorManifest object.
    """
    total_duration = timeline.total_duration
    total_frames = int(total_duration * fps)

    # Group actions by layer
    layer_actions: dict[str, Any] = {}
    for action in timeline.actions:
        lid = str(action.layer_id)
        if lid not in layer_actions:
            layer_actions[lid] = []
        layer_actions[lid].append(action)

    layers = []
    for layer_id, actions in layer_actions.items():
        if not actions:
            continue

        # Calculate visible range from actions
        min_start = min(a.start_time for a in actions)
        max_end = max(a.start_time + a.duration for a in actions)

        start_frame = int(min_start * fps)
        end_frame = int(max_end * fps)

        # Get animation type from first action
        anim_type = actions[0].reveal_style.value.lower() if actions else "drag"

        # Create folder name from layer_id (sanitize)
        folder_name = layer_id.replace(" ", "_").replace("/", "_").lower()

        layer_name = layer_names.get(layer_id, layer_id) if layer_names else layer_id

        layers.append(
            LayerManifest(
                id=layer_id,
                name=layer_name,
                sequence_folder=f"{folder_name}/",
                animation_type=anim_type,
                visible_range=(start_frame, end_frame),
            )
        )

    return CompositorManifest(
        total_frames=total_frames,
        fps=fps,
        duration_seconds=total_duration,
        layers=layers,
    )
