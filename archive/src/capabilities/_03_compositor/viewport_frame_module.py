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

from src.core._02_capabilities._03_compositor._02_viewport.viewport_layer_module import (
    composite_viewport_layer,
)
from src.core._02_capabilities._03_compositor._10_services.layer_service import (
    LayerRetrievalService,
)

from ..compositor_protocol import (
    CameraEntity,
    CoordinateMapperPort,
    ImageProcessingPort,
    ViewportEntity,
    WorldEntity,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        AnimationController,
    )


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
