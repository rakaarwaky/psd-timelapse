"""
Module: frame_processor.py

Tujuan:
    Raw frame → Processed frame ready for encoding

Masalah:
    Frames may need color space conversion, resize, or format adjustment before encoding

Solusi:
    Processes frames through format pipeline: color space → resize → pixel format → encode-ready
"""

from collections.abc import Callable
from typing import Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    AnimatorProtocol as AnimationController,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerEntity,
    RenderFrame,
)


def process_frame_action(
    service: AnimationController, time: float, action: Any
) -> None:
    """Update service state based on action progress."""
    if not action:
        return

    if time >= action.start_time and time <= (action.start_time + action.duration):
        p = (time - action.start_time) / action.duration
        service.update(action, p)
    elif time > (action.start_time + action.duration):
        service.update(action, 1.0)


def render_frame(
    f: int,
    layer: LayerEntity,
    get_layer_image: Callable[[LayerEntity], Any],
    service: Any = None,
) -> RenderFrame:
    """Generate the RenderFrame object for a given frame index."""
    base_image = get_layer_image(layer)
    state = None
    config = getattr(service, "config", None) if service else None

    if service and hasattr(service, "get_layer_state"):
        state = service.get_layer_state(str(layer.id))

    if state and config:
        from PIL import Image

        if isinstance(base_image, Image.Image):
            # Create full transparent canvas
            canvas = Image.new(
                "RGBA",
                (int(config.canvas_width), int(config.canvas_height)),
                (0, 0, 0, 0),
            )

            # Determine visibility
            visible = state.get("visible", True)
            if not visible:
                return RenderFrame(f, layer.id, canvas, "active")

            # Get positions and opacity
            opacity = state.get("opacity", 1.0)

            # Check if layer.position is a Vector2D or tuple
            layer_pos = layer.position
            layer_x = getattr(
                layer_pos,
                "x",
                layer_pos[0]
                if isinstance(layer_pos, tuple)
                else config.canvas_width / 2,
            )
            layer_y = getattr(
                layer_pos,
                "y",
                layer_pos[1]
                if isinstance(layer_pos, tuple)
                else config.canvas_height / 2,
            )

            pos = state.get("position", (layer_x, layer_y))

            # Prepare layer image
            layer_img = base_image.copy()
            if layer_img.mode != "RGBA":
                layer_img = layer_img.convert("RGBA")

            # Apply opacity
            if opacity < 1.0:
                r, g, b, a = layer_img.split()
                a = a.point(lambda x: int(x * opacity))
                layer_img = Image.merge("RGBA", (r, g, b, a))

            # Position mapping (Domain is usually center-based, PIL paste is top-left)
            center_x = pos[0] if isinstance(pos, tuple) else getattr(pos, "x", layer_x)
            center_y = pos[1] if isinstance(pos, tuple) else getattr(pos, "y", layer_y)

            paste_x = int(center_x - layer_img.width / 2)
            paste_y = int(center_y - layer_img.height / 2)

            canvas.paste(layer_img, (paste_x, paste_y), layer_img)

            return RenderFrame(f, layer.id, canvas, "active")

    return RenderFrame(f, layer.id, base_image, "active")
