"""
Module: setup_layout.py

Tujuan:
    Menyediakan lingkungan setup dan utilitas visual debugging untuk pengujian pemetaan (mapping) layout.

Masalah:
    Sulitnya memverifikasi perhitungan transformasi koordinat `Rect` secara manual tanpa representasi visual yang jelas.

Solusi:
    Mengimplementasikan helper `setup_layout_env` dan `visualize_mapping` yang menggunakan `ImageProcessingPort` untuk merender rectangle debugging.
"""

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    Rect,
    Vector2,
)

_image_engine = Adapter_Pillow_Image()


class _SimplePngDebugger:
    """Minimal replacement for the legacy PngDebugAdapter."""

    def __init__(self, output_dir: str):
        self._output_dir = output_dir

    def capture_frame(self, img, name: str = "debug"):
        from pathlib import Path

        path = Path(self._output_dir) / f"{name}.png"
        img.save(str(path))


def setup_layout_env(test_case):
    """Setup testing environment for layout scenarios."""
    from tests._00_foundation.helper_test_output import get_output_dir

    test_case.output_dir = get_output_dir(test_case)
    test_case.debug_port = _SimplePngDebugger(str(test_case.output_dir))


class LayoutVisualizer:
    """Helper to create premium visual debuggers for Coordinate Mapping."""

    def __init__(self, image_engine):
        self.engine = image_engine

    def draw_world_grid(
        self, img, mapper, bounds_rect, step=100, color=(50, 50, 50), label=False
    ):
        """Draw a major grid for World Space context."""
        # Major lines
        x_start = (bounds_rect.x // step) * step
        x_end = bounds_rect.x + bounds_rect.width
        y_start = (bounds_rect.y // step) * step
        y_end = bounds_rect.y + bounds_rect.height

        # Grid lines (Vertical)
        for x in range(int(x_start), int(x_end) + step, step):
            p1 = mapper.world_to_viewport(Vector2(x, bounds_rect.y))
            p2 = mapper.world_to_viewport(Vector2(x, y_end))
            img = self.engine.draw_line(
                img, (int(p1.x), int(p1.y)), (int(p2.x), int(p2.y)), color, 1
            )
            if label and x % (step * 2) == 0:
                img = self.engine.draw_text(img, (int(p1.x) + 2, 5), f"{x}", color)

        # Grid lines (Horizontal)
        for y in range(int(y_start), int(y_end) + step, step):
            p1 = mapper.world_to_viewport(Vector2(bounds_rect.x, y))
            p2 = mapper.world_to_viewport(Vector2(x_end, y))
            img = self.engine.draw_line(
                img, (int(p1.x), int(p1.y)), (int(p2.x), int(p2.y)), color, 1
            )
            if label and y % (step * 2) == 0:
                img = self.engine.draw_text(img, (5, int(p1.y) + 2), f"{y}", color)
        return img

    def draw_frustum(
        self, img, mapper, world_rect, color=(255, 255, 0), label="Camera"
    ):
        """Draw a camera frustum with labeled corners."""
        # Calculate viewport corners
        tl = mapper.world_to_viewport(Vector2(world_rect.x, world_rect.y))
        br = mapper.world_to_viewport(
            Vector2(world_rect.x + world_rect.width, world_rect.y + world_rect.height)
        )

        tr = mapper.world_to_viewport(
            Vector2(world_rect.x + world_rect.width, world_rect.y)
        )
        bl = mapper.world_to_viewport(
            Vector2(world_rect.x, world_rect.y + world_rect.height)
        )

        # Draw box
        img = self.engine.draw_line(
            img, (int(tl.x), int(tl.y)), (int(tr.x), int(tr.y)), color, 3
        )
        img = self.engine.draw_line(
            img, (int(tr.x), int(tr.y)), (int(br.x), int(br.y)), color, 3
        )
        img = self.engine.draw_line(
            img, (int(br.x), int(br.y)), (int(bl.x), int(bl.y)), color, 3
        )
        img = self.engine.draw_line(
            img, (int(bl.x), int(bl.y)), (int(tl.x), int(tl.y)), color, 3
        )

        # Labels
        img = self.engine.draw_text(img, (int(tl.x) + 5, int(tl.y) + 5), label, color)
        img = self.engine.draw_text(
            img,
            (int(tl.x) + 5, int(tl.y) + 25),
            f"W:({int(world_rect.x)},{int(world_rect.y)})",
            color,
        )
        img = self.engine.draw_text(
            img,
            (int(br.x) - 100, int(br.y) - 25),
            f"W:({int(world_rect.x + world_rect.width)},{int(world_rect.y + world_rect.height)})",
            color,
        )
        return img


def visualize_mapping(  # noqa: PLR0913
    debugger, source: Rect, target: Rect, canvas_w: int, canvas_h: int, filename: str
):
    """
    Draws the source and target rects on a canvas using ImageProcessingPort.
    """
    # 1. Create canvas
    img = _image_engine.create_empty_image(
        canvas_w, canvas_h, color=(50, 50, 50), mode="RGB"
    )

    # 2. Draw Source (Red)
    img = _image_engine.draw_rectangle(
        img,
        top_left=(int(source.x), int(source.y)),
        bottom_right=(int(source.x + source.width), int(source.y + source.height)),
        color=(255, 100, 100),
        width=3,
    )
    img = _image_engine.draw_text(
        img, (int(source.x + 5), int(source.y + 5)), "Source", color=(255, 100, 100)
    )

    # 3. Draw Target (Green)
    img = _image_engine.draw_rectangle(
        img,
        top_left=(int(target.x), int(target.y)),
        bottom_right=(int(target.x + target.width), int(target.y + target.height)),
        color=(100, 255, 100),
        width=3,
    )
    img = _image_engine.draw_text(
        img,
        (int(target.x + 5), int(target.y + target.height - 15)),
        "Target",
        color=(100, 255, 100),
    )

    debugger.capture_frame(img, name=filename)
