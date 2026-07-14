"""
Module: capabilities_viewport_frame.py

Tujuan:
    Viewport config + frame → Viewport-aware frame composition

Masalah:
    Frame composition must respect current viewport zoom/pan state

Solusi:
    ViewportComposer class for viewport-aware frame composition
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D as Vector2
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    CameraEntity,
    LayerAnimState,
    LayerEntity,
)
from modules.shared.src.common.contract_adapter_port import ImageProcessingPort
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity

from modules.shared.src.compositor.contract_layer_service import LayerRetrievalProtocol


class ViewportComposer:
    """Viewport-aware frame composition with coordinate transformation."""

    # [Public] Main orchestration entry — called directly by the agent to compose a viewport frame
    @staticmethod
    def compose_viewport_frame(
        world: WorldEntity, viewport: Any, camera: CameraEntity,
        controller: Any, layer_service: LayerRetrievalProtocol,
        image_processor: ImageProcessingPort,
        coordinate_mapper: Any = None,
        mask_generator_fn: Callable[..., Any] | None = None,
        apply_mask_fn: Callable[..., Any] | None = None,
    ) -> Any:
        """Compose a complete animation frame using Camera coordinates."""
        frame = image_processor.create_empty_image(
            viewport.output_width, viewport.output_height, viewport.background_color
        )
        mapper = coordinate_mapper
        for layer in world.scene.calculate_iterate_visible():
            state = controller.get_layer_state(layer.id)
            if state and state.visible and state.opacity > 0:
                frame = ViewportComposer.composite_viewport_layer(
                    frame, layer, state, mapper, layer_service,
                    mask_generator_fn=mask_generator_fn, apply_mask_fn=apply_mask_fn,
                    image_processor=image_processor,
                )
        return frame

    # [Helper] Composite a single viewport layer with animation state and camera transform
    @staticmethod
    def composite_viewport_layer(
        base: Any, layer: LayerEntity, state: LayerAnimState,
        mapper: Any, layer_service: LayerRetrievalProtocol,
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
