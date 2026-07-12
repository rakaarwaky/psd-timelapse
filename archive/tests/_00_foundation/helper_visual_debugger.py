"""
Module: helper_visual_debugger.py

Tujuan:
    Menyediakan kelas basis untuk Regression Test Visual yang menangani otomatisasi direktori dan penyimpanan gambar.

Masalah:
    Duplikasi logika setup direktori output dan boilerplate penyimpanan gambar di setiap test scenario visual.

Solusi:
    Mengimplementasikan `VisualTestBase` yang menyediakan metode `_save_debug_image` menggunakan `ImageProcessingPort`.
"""

import os
import unittest
from typing import Any, Callable

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    ViewportEntity,
)

_image_engine = Adapter_Pillow_Image()


class VisualTestBase(unittest.TestCase):
    """
    Base class for Visual Regression Tests.
    Handles directory setup and image saving.
    """

    def setUp(self) -> None:
        """Prepare output directory."""
        from tests._00_foundation.helper_test_output import (
            get_output_dir,  # noqa: PLC0415
        )

        # Use unified helper to get: {session}/{scenario}/{test_name}
        self.output_dir = str(get_output_dir(self))
        self.image_processor = _image_engine
        print(f"[VisualTest] Output: {self.output_dir}")

    def _save_debug_image(
        self,
        name: str,
        viewport: ViewportEntity,
        draw_fn: Callable[[Any], Any],
    ) -> None:
        """Helper to create and save a debug image using ImageProcessingPort."""
        img = _image_engine.create_empty_image(
            int(viewport.dimensions.width),
            int(viewport.dimensions.height),
            color=(30, 30, 30),
            mode="RGB",
        )

        # Draw viewport border
        img = _image_engine.draw_rectangle(
            img,
            top_left=(0, 0),
            bottom_right=(
                int(viewport.dimensions.width) - 1,
                int(viewport.dimensions.height) - 1,
            ),
            color=(0, 0, 0, 0),
            outline=(128, 128, 128, 255),
            width=1,
        )

        # Call the drawing function which now only takes the image
        img = draw_fn(img)

        output_path = os.path.join(self.output_dir, f"{name}.png")
        # Save via port
        self.image_processor.save_image(img, output_path)
        print(f"[Output] Created visualization: {output_path}")
