"""
Module: mock_renderer_factory.py

Tujuan:
    Menyediakan factory untuk membuat mock rendering system (compositor, animator) dalam satu bundle terkonfigurasi.

Masalah:
    Instantiasi renderer system yang tersebar di test mempersulit konfigurasi konsisten antar skenario.

Solusi:
    Factory function yang mengembalikan tuple (compositor_mock, animator_mock) yang sudah terwire dan siap digunakan.
"""

import os

from tests._00_foundation.domain_imports import Adapter_Pillow_Image


class MockRenderer:
    def __init__(self, asset_dir=None):
        self.image_processor = Adapter_Pillow_Image()
        # Handle optional asset dir for cursor loading
        self.cursor_img = None
        if asset_dir:
            cursor_path = os.path.join(asset_dir, "assets/macos_cursor.png")
            try:
                self.cursor_img = self.image_processor.open_image(cursor_path)
            except FileNotFoundError:
                pass

    def render_cursor(self, layers, cursor_state, frame):
        if not cursor_state or not cursor_state.position:
            return frame
        pos = cursor_state.position

        if self.cursor_img:
            x, y = int(pos.x), int(pos.y)
            try:
                return self.image_processor.paste(
                    frame, self.cursor_img, (x, y), mask=self.cursor_img
                )
            except Exception:
                return frame
        else:
            # Fallback circle cursor
            r = 10
            return self.image_processor.draw_ellipse(
                frame,
                (int(pos.x - r), int(pos.y - r)),
                (int(pos.x + r), int(pos.y + r)),
                color=(255, 0, 0, 255),
                width=3,
                fill=False,
            )


class DynamicCursorRenderer:
    """Renders the dynamic cursor (Hand/Brush) onto the canvas content."""

    def __init__(self):
        self.image_processor = Adapter_Pillow_Image()

    def render_cursor(self, layer_list, cursor_state, frame):
        if not cursor_state or not cursor_state.position:
            return frame
        pos = cursor_state.position

        # Simple Cursor Triangle (White with black outline)
        # Note: ImageProcessingPort doesn't have draw_polygon, so we use draw_line for now
        # or we could add it to the port if needed.
        # For a simple triangle, 3 lines.
        p1 = (int(pos.x), int(pos.y))
        p2 = (int(pos.x), int(pos.y + 20))
        p3 = (int(pos.x + 12), int(pos.y + 12))

        frame = self.image_processor.draw_line(
            frame, p1, p2, (255, 255, 255, 255), width=2
        )
        frame = self.image_processor.draw_line(
            frame, p2, p3, (255, 255, 255, 255), width=2
        )
        frame = self.image_processor.draw_line(
            frame, p3, p1, (255, 255, 255, 255), width=2
        )

        return frame
