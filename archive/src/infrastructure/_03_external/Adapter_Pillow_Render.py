"""
Module: Adapter_Pillow_Render.py

Tujuan:
    Implementasi RendererPort menggunakan library Pillow (PIL).

Masalah:
    Kebutuhan akan basis rendering yang stabil dan kompatibel secara luas untuk lingkungan tanpa GPU.

Solusi:
    Adapter_Pillow_Render yang menangani komposit layer, transformasi viewport, penanganan opacity, dan rendering kursor secara CPU-bound.
"""

from __future__ import annotations

from typing import Any, Protocol

from src.infrastructure._03_external.external_protocol import (
    CameraEntity,
    CoordinateMapper,
    LayerEntity,
    RendererPort,
    Vector2,
    WorldEntity,
)


class ViewportProtocol(Protocol):
    """Protocol for viewport-like objects used in rendering."""

    output_width: int
    output_height: int
    background_color: tuple[int, int, int, int]


try:
    from PIL import Image, ImageDraw

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False
    Image = None  # type: ignore[assignment]


class Adapter_Pillow_Render(RendererPort):
    """
    Adapter for rendering frames using Pillow (PIL) library.

    Composites visible layers based on camera position and zoom.
    """

    def __init__(self) -> None:
        if not HAS_PILLOW:
            raise ImportError("Pillow not installed. Run: pip install Pillow")

    def render_frame(
        self, world: WorldEntity, camera: CameraEntity, viewport: Any
    ) -> Any:
        """Render a complete frame."""
        # Note: viewport should conform to ViewportProtocol
        frame = self.create_blank_frame(viewport)
        mapper = CoordinateMapper(camera, viewport)

        # Render visible layers in order
        for layer in world.scene.calculate_iterate_visible():
            if mapper.is_visible(layer.bounds):
                frame = self.composite_layer(frame, layer, camera, viewport)

        return frame

    def composite_layer(
        self,
        base_image: Any,
        layer: LayerEntity,
        camera: CameraEntity,
        viewport: Any,
        opacity_override: float | None = None,
    ) -> Any:
        """Composite a single layer onto base image."""
        if layer.image_data is None:
            return base_image

        mapper = CoordinateMapper(camera, viewport)

        # Get layer image
        layer_img = layer.image_data
        if not isinstance(layer_img, Image.Image):
            # Handle raw bytes or other formats
            return base_image

        # Transform position to viewport space
        viewport_rect = mapper.world_rect_to_viewport(layer.bounds)

        # Scale layer image based on zoom
        new_width = int(viewport_rect.width)
        new_height = int(viewport_rect.height)

        if new_width <= 0 or new_height <= 0:
            return base_image

        # Resize layer image
        try:
            scaled_layer = layer_img.resize(
                (new_width, new_height), Image.Resampling.LANCZOS
            )
        except Exception:
            return base_image

        # Apply opacity
        opacity = opacity_override if opacity_override is not None else layer.opacity
        if opacity < 1.0:
            scaled_layer = self._apply_opacity(scaled_layer, opacity)

        # Composite onto base
        paste_x = int(viewport_rect.x)
        paste_y = int(viewport_rect.y)

        try:
            if scaled_layer.mode == "RGBA":
                base_image.paste(scaled_layer, (paste_x, paste_y), scaled_layer)
            else:
                base_image.paste(scaled_layer, (paste_x, paste_y))
        except Exception:
            pass

        return base_image

    def _apply_opacity(self, img: Any, opacity: float) -> Any:
        """Apply opacity to an image."""
        if img.mode != "RGBA":
            img = img.convert("RGBA")

        # Multiply alpha channel by opacity
        r, g, b, a = img.split()
        a = a.point(lambda x: int(x * opacity))
        return Image.merge("RGBA", (r, g, b, a))

    def create_blank_frame(self, viewport: Any) -> Any:
        """Create a blank frame with background color."""
        color = getattr(viewport, "background_color", (0, 0, 0, 0))
        return Image.new("RGBA", (viewport.output_width, viewport.output_height), color)

    def save_frame(self, image: Any, file_path: str, format: str = "PNG") -> None:
        """Save image to file."""
        image.save(file_path, format=format)

    def draw_cursor(
        self,
        frame: Any,
        position: Vector2,
        size: int = 20,
        color: tuple[Any, ...] = (0, 0, 0, 200),
    ) -> Any:
        """Draw a cursor indicator on the frame."""
        draw = ImageDraw.Draw(frame)

        # Draw a simple arrow cursor
        x, y = int(position.x), int(position.y)
        points = [
            (x, y),
            (x, y + size),
            (x + size * 0.3, y + size * 0.7),
            (x + size * 0.5, y + size * 0.7),
            (x + size * 0.7, y + size),
            (x + size * 0.5, y + size * 0.5),
            (x + size, y + size * 0.5),
        ]
        draw.polygon(points, fill=color)

        return frame
