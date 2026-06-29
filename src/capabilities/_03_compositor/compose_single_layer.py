"""
Module: compose_single_layer.py

Tujuan:
    Layer image + base frame + blend mode → Composited frame

Masalah:
    Each layer must be blended onto the frame with correct blend mode and position

Solusi:
    Composites one layer onto the base frame using the specified blend mode and opacity at the correct position
"""

from typing import Any

from src.core._01_taxonomy._05_contracts._03_protocols.brush_tool_factory_protocol import (
    BrushToolFactoryProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.mask_generator_protocol import (
    MaskGeneratorProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.path_generator_protocol import (
    PathGeneratorProtocol,
)
from src.core._02_capabilities._03_compositor._09_compose.apply_reveal_mask import (
    apply_reveal_mask,
)
from src.core._02_capabilities._03_compositor._09_compose.safe_paste import (
    safe_paste,
)
from src.core._02_capabilities._03_compositor._10_services.layer_service import (
    LayerRetrievalService,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    BrushCursorData,
    LayerEntity,
)

from ..compositor_protocol import ImageProcessingPort


def _as_float(value: Any, default: float = 0.0) -> float:
    if hasattr(value, "value"):
        try:
            return float(value.value)
        except (TypeError, ValueError):
            return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def compose_single_layer(  # noqa: PLR0913
    psd: Any,
    layer: LayerEntity,
    state: Any,
    layer_service: LayerRetrievalService,
    mask_generator_fn: MaskGeneratorProtocol | None,
    path_generator_fn: PathGeneratorProtocol | None,
    brush_tool_factory_fn: BrushToolFactoryProtocol | None,
    image_processor: ImageProcessingPort,
    brush_cursors: list[BrushCursorData],
) -> Any:
    """Process and composite a single layer onto the PSD."""
    img = layer_service.get_layer_image(layer)
    if not img:
        return psd

    # Position Calculation (Sub-pixel)
    # Center-based coordinates
    raw_x = state.position.x - layer.bounds.width / 2
    raw_y = state.position.y - layer.bounds.height / 2

    pos_x = int(raw_x)
    pos_y = int(raw_y)

    # Apply Opacity
    opacity = _as_float(getattr(state, "opacity", 1.0), default=1.0)
    if opacity < 1.0:
        img = image_processor.apply_opacity(img, opacity)

    # Apply Reveal Mask
    img = apply_reveal_mask(
        img,
        state,
        layer,
        mask_generator_fn,
        path_generator_fn,
        brush_tool_factory_fn,
        image_processor,
        brush_cursors,
    )

    # Blur (TEST: Enabled)
    if hasattr(state, "velocity"):
        img, blur_offset = image_processor.apply_motion_blur(img, state.velocity)
        pos_x += blur_offset[0]
        pos_y += blur_offset[1]

    # Composite
    return safe_paste(psd, img, (pos_x, pos_y), image_processor=image_processor)
