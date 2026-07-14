"""
Module: viewport_frame_module.py

Tujuan:
    Viewport config + frame → Viewport-aware frame composition module

Masalah:
    Frame composition must respect current viewport zoom/pan state

Solusi:
    Module that provides viewport-aware frame composition with coordinate transformation
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._03_compositor._10_services.layer_service import (
    LayerRetrievalService,
)

from ..compositor_protocol import (
    CameraEntity,
    CoordinateMapperPort,
    ImageProcessingPort,
    LayerAnimState,
    LayerEntity,
    ViewportEntity,
    WorldEntity,
)
from ..compositor_protocol import (
    Vector2D as Vector2,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        AnimationController,
    )


def composite_viewport_layer(  # noqa: PLR0913, PLR0912
    base: Any,
    layer: LayerEntity,
    state: LayerAnimState,
    mapper: CoordinateMapperPort,
    layer_service: LayerRetrievalService,
    image_processor: ImageProcessingPort,
    mask_generator_fn: Callable[..., Any] | None = None,
    apply_mask_fn: Callable[..., Any] | None = None,
) -> Any:
    """Composite a single layer with animation state and camera transform."""
    if layer.image_data is None:
        return base
    layer_img = layer_service.get_layer_image(layer)
    if layer_img is None:
        return base
    if state.position.x != 0 or state.position.y != 0:
        viewport_pos = mapper.world_to_viewport(state.position)
    else:
        viewport_pos = mapper.world_to_viewport(Vector2(layer.bounds.x, layer.bounds.y))
    new_width = int(layer.bounds.width * mapper.camera.zoom)
    new_height = int(layer.bounds.height * mapper.camera.zoom)
    if new_width <= 0 or new_height <= 0:
        return base
    img_to_composite = layer_img
    if 0 < state.reveal_progress < 1.0 and state.path and mask_generator_fn and apply_mask_fn:
        mask = mask_generator_fn(
            layer_size=layer_img.size, path=state.path, progress=state.reveal_progress,
            brush_size=state.brush_size, layer_origin=Vector2(layer.bounds.x, layer.bounds.y),
        )
        if image_processor:
            img_to_composite = apply_mask_fn(layer_img, mask, image_processor)
        else:
            img_to_composite = apply_mask_fn(layer_img, mask)
    try:
        scaled = image_processor.resize(img_to_composite, (new_width, new_height), "lanczos")
    except Exception:
        return base
    if state.opacity < 1.0:
        scaled = image_processor.apply_opacity(scaled, state.opacity)
    try:
        base = image_processor.paste_image(base, scaled, (int(viewport_pos.x), int(viewport_pos.y)), use_alpha=True)
    except Exception:
        pass
    return base


def compose_viewport_frame(  # noqa: PLR0913
    world: WorldEntity,
    viewport: ViewportEntity,
    camera: CameraEntity,
    controller: AnimationController,
    layer_service: LayerRetrievalService,
    image_processor: ImageProcessingPort,
    # Injected Dependencies
    coordinate_mapper: CoordinateMapperPort | None = None,
    mask_generator_fn: Callable[..., Any] | None = None,
    apply_mask_fn: Callable[..., Any] | None = None,
) -> Any:
    """Compose a complete animation frame using Camera coordinates."""
    # Create blank frame using taxonomy constants
    frame = image_processor.create_empty_image(
        viewport.output_width, viewport.output_height, viewport.background_color
    )

    mapper = coordinate_mapper  # type: ignore[assignment]

    # Compose visible layers in order with animation states
    for layer in world.scene.calculate_iterate_visible():
        state = controller.get_layer_state(layer.id)
        if state and state.visible and state.opacity > 0:
            frame = composite_viewport_layer(
                frame,
                layer,
                state,
                mapper,
                layer_service,
                mask_generator_fn=mask_generator_fn,
                apply_mask_fn=apply_mask_fn,
                image_processor=image_processor,
            )

    return frame
