"""
Module: viewport_layer_module.py

Tujuan:
    Layer bounds + viewport → Layer position in viewport coordinates

Masalah:
    Layer world positions must be transformed to viewport pixel coordinates

Solusi:
    Transforms layer bounds from world space to viewport space using current camera state
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

# Direct taxonomy imports to avoid circular dependency with compositor_protocol
from src.core._02_capabilities._03_compositor._10_services.layer_service import (
    LayerRetrievalService,
)

from ..compositor_protocol import (
    CoordinateMapperPort,
    ImageProcessingPort,
    LayerAnimState,
    LayerEntity,
)
from ..compositor_protocol import (
    Vector2D as Vector2,
)


def composite_viewport_layer(  # noqa: PLR0913, PLR0912
    base: Any,
    layer: LayerEntity,
    state: LayerAnimState,
    mapper: CoordinateMapperPort,
    layer_service: LayerRetrievalService,
    image_processor: ImageProcessingPort,
    # Injected Dependencies
    mask_generator_fn: Callable[..., Any] | None = None,
    apply_mask_fn: Callable[..., Any] | None = None,
) -> Any:
    """Composite a single layer with animation state and camera transform."""
    if layer.image_data is None:
        return base

    # Get or create layer image using service
    layer_img = layer_service.get_layer_image(layer)
    if layer_img is None:
        return base

    # Calculate position based on animation state
    if state.position.x != 0 or state.position.y != 0:
        # Use animated position
        viewport_pos = mapper.world_to_viewport(state.position)
    else:
        # Use original layer position
        viewport_pos = mapper.world_to_viewport(Vector2(layer.bounds.x, layer.bounds.y))

    # Scale based on camera zoom
    new_width = int(layer.bounds.width * mapper.camera.zoom)
    new_height = int(layer.bounds.height * mapper.camera.zoom)

    if new_width <= 0 or new_height <= 0:
        return base

    # 1. Apply Mask to Original (if needed)
    img_to_composite = layer_img
    if (
        0 < state.reveal_progress < 1.0
        and state.path
        and mask_generator_fn
        and apply_mask_fn
    ):
        mask = mask_generator_fn(
            layer_size=layer_img.size,
            path=state.path,
            progress=state.reveal_progress,
            brush_size=state.brush_size,
            layer_origin=Vector2(layer.bounds.x, layer.bounds.y),
        )
        # Fix: apply_mask_to_layer usually takes image_processor if strict,
        # but here we follow the signature of what we inject.
        # Check if apply_mask_fn expects image_processor.
        # Assuming apply_mask_fn is 'apply_mask_to_layer' which does require it.
        if image_processor:
            img_to_composite = apply_mask_fn(layer_img, mask, image_processor)
        else:
            # Fallback if the fn doesn't need it or we assume it's bound
            img_to_composite = apply_mask_fn(layer_img, mask)

    # 2. Scale
    try:
        scaled = image_processor.resize(
            img_to_composite, (new_width, new_height), "lanczos"
        )
    except Exception:
        return base

    # 3. Opacity
    if state.opacity < 1.0:
        scaled = image_processor.apply_opacity(scaled, state.opacity)

    # Paste onto base
    paste_x = int(viewport_pos.x)
    paste_y = int(viewport_pos.y)

    try:
        base = image_processor.paste_image(
            base, scaled, (paste_x, paste_y), use_alpha=True
        )
    except Exception:
        pass

    return base
