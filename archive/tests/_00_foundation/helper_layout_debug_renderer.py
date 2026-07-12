"""
Module: helper_layout_debug_renderer.py

Tujuan:
    Menyediakan helper untuk merender layout debug visualization ke PNG untuk inspeksi manual selama development.

Masalah:
    Debugging layout issue sulit tanpa visualisasi visual; tanpa helper ini, developer harus print koordinat saja.

Solusi:
    Helper yang menggambar bounding boxes dan labels layer ke PNG menggunakan PIL untuk debug output.
"""

from typing import Any

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    CoordinateMapper,
    Rect,
)

_image_engine = Adapter_Pillow_Image()


class LayoutDebugRenderer:
    """
    Test Helper: Renders scene using LayoutManager (coords) and PipelineManager (pixels).
    Enforces separation of concerns.
    """

    def __init__(self, world: Any, mapper: CoordinateMapper, backend: Any):
        self.world = world
        self.mapper = mapper
        self.backend = backend

    def draw(self, img: Any) -> Any:
        """
        Draws the scene using the backend (ImageProcessingPort).
        """
        # 1. Draw Canvas Outline (using draw_line for outline-only)
        psd_rect = Rect(0, 0, self.world.width, self.world.height)
        s_rect = self.mapper.world_rect_to_viewport(psd_rect)

        sx1, sy1 = int(s_rect.x), int(s_rect.y)
        sx2 = int(s_rect.x + s_rect.width)
        sy2 = int(s_rect.y + s_rect.height)
        canvas_color = (255, 255, 255, 255)
        img = _image_engine.draw_line(img, (sx1, sy1), (sx2, sy1), canvas_color, 2)
        img = _image_engine.draw_line(img, (sx2, sy1), (sx2, sy2), canvas_color, 2)
        img = _image_engine.draw_line(img, (sx2, sy2), (sx1, sy2), canvas_color, 2)
        img = _image_engine.draw_line(img, (sx1, sy2), (sx1, sy1), canvas_color, 2)

        layers = list(self.world.scene.calculate_iterate_all())

        for layer in layers:
            if not self.mapper.is_visible(layer.bounds):
                continue

            s_r = self.mapper.world_rect_to_viewport(layer.bounds)

            # 2. Render Image (Delegated to Backend)
            layer_image = getattr(layer, "image_data", None)
            if layer_image:
                try:
                    target_w = int(s_r.width)
                    target_h = int(s_r.height)

                    if target_w > 0 and target_h > 0:
                        # Backend handles resizing logic
                        resized_layer = self.backend.resize(
                            layer_image, (target_w, target_h)
                        )

                        # Backend handles pasting logic (mutates in-place, returns None)
                        self.backend.paste(img, resized_layer, (int(s_r.x), int(s_r.y)))
                except Exception as e:
                    print(f"Failed to render layer {layer.name}: {e}")

            # 3. Draw Debug Outline (using draw_line for outline-only)
            lx1, ly1 = int(s_r.x), int(s_r.y)
            lx2 = int(s_r.x + s_r.width)
            ly2 = int(s_r.y + s_r.height)
            layer_color = (0, 255, 255)
            img = _image_engine.draw_line(img, (lx1, ly1), (lx2, ly1), layer_color, 2)
            img = _image_engine.draw_line(img, (lx2, ly1), (lx2, ly2), layer_color, 2)
            img = _image_engine.draw_line(img, (lx2, ly2), (lx1, ly2), layer_color, 2)
            img = _image_engine.draw_line(img, (lx1, ly2), (lx1, ly1), layer_color, 2)

        img = _image_engine.draw_text(
            img,
            (30, 30),
            "Auto-Layout Real Render (Factory)",
            color=(255, 255, 255),
            font_size=28,
        )
        return img
