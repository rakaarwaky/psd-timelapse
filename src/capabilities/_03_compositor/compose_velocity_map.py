"""
Module: compose_velocity_map.py

Tujuan:
    Per-layer velocities → Velocity map for motion blur pass

Masalah:
    Motion blur needs a per-pixel velocity field, not per-layer

Solusi:
    Builds a velocity map from per-layer motion vectors, rasterized to frame buffer resolution
"""
from collections.abc import Callable
from typing import Any

from ..compositor_protocol import ImageProcessingPort
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    LayerEntity,
    Vector2D as Vector2,
)
from src.core._02_capabilities._03_compositor._10_services.layer_service import LayerRetrievalService

# Blind Logic: No imports from animator or ports.
# Dependencies must be injected.


def compose_velocity_map(  # noqa: PLR0913
    layer_states: dict[str, Any],
    find_layer_func: Callable[[str], LayerEntity | None],
    layer_service: LayerRetrievalService,
    width: int,
    height: int,
    image_processor: ImageProcessingPort,
    apply_reveal_mask_fn: Callable[[Any, float], Any] | None = None,
) -> Any:
    """
    Generate Velocity Map (R=VelX, G=VelY, B=0).
    Returns: Velocity Map object (abstracted).
    """

    # Initialize Buffer via image_processor
    # We use create_empty_image but the adapter will handle it as a numpy buffer if needed
    # Actually, let's assume the processor returns a "buffer" object that can be passed back
    velocity_buffer = image_processor.create_empty_image(width, height, color=(0, 0, 0, 0), mode="RGB")
 
    # Sort Layers (Z-Index)
    queue = []
    for lid, state in layer_states.items():
        if not state.visible or state.opacity <= 0:
            continue
        layer = find_layer_func(lid)
        if layer:
            queue.append((layer, state))
 
    queue.sort(key=lambda x: x[0].z_index)
 
    for layer, state in queue:
        # 1. Check if layer has velocity
        velocity = getattr(state, "velocity", None)
        if not velocity:
            velocity = Vector2(0, 0)
 
        # 2. Get Layer Image (for Alpha Mask)
        img = layer_service.get_layer_image(layer)
        if not img:
            continue
 
        # Apply Opacity
        if state.opacity < 1.0:
            img = image_processor.apply_opacity(img, state.opacity)
 
        # Apply Reveal Mask
        if hasattr(state, "reveal_progress") and state.reveal_progress < 1.0:
            if apply_reveal_mask_fn:
                img = apply_reveal_mask_fn(img, state.reveal_progress)
 
        # 3. Position Layer
        raw_x = state.position.x - layer.bounds.width / 2
        raw_y = state.position.y - layer.bounds.height / 2
        pos_x, pos_y = int(raw_x), int(raw_y)
 
        # 4. Blend into velocity buffer via port
        velocity_buffer = image_processor.blend_velocity_layer(
            velocity_buffer,
            img,
            (pos_x, pos_y),
            (velocity.x, velocity.y, 0.0)
        )
 
    return velocity_buffer
