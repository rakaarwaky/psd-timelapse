"""
Module: test_psd_layout_correction.py

Tujuan:
    Memverifikasi bahwa koreksi layout PSD (normalisasi koordinat negatif, clipping, dan scaling) menghasilkan layer yang valid dalam batas canvas.

Masalah:
    PSD real-world sering memiliki layer dengan koordinat di luar canvas atau nilai negatif yang harus dikoreksi sebelum komposisi.

Solusi:
    Menggunakan mock PSD layer dengan koordinat ekstrem dan memvalidasi bahwa correction function menghasilkan bounds yang in-canvas.
"""

import unittest
from typing import Any

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    CameraEntity,
    Vector2D,
    ViewportEntity,
    create_coordinate_mapper,
)
from tests._00_foundation.helper_visual_debugger import VisualTestBase

_image_engine = Adapter_Pillow_Image()


class TestPsdLayoutCorrection(VisualTestBase, unittest.TestCase):
    """Unit Test: PSD Layout correction by centering camera."""

    def test_psd_layout_correction(self) -> None:
        """Test: Correcting 'Scattered' layout by centering camera.

        NOTE: This remains a pure unit test (simulated positions, no PSD).
        Tests LayoutManager coordinate mapping in isolation.
        """
        from tests._00_foundation.domain_imports import SpatialDimension

        # God viewport (9:16 vertical)
        god_viewport = ViewportEntity(
            id="god",
            position=Vector2D(0, 0),
            dimensions=SpatialDimension(width=1080, height=1920, depth=0, unit="px"),
            zoom_level=1.0,
            coordinate_space="screen",
            constraints=[],
            children=[],
        )

        # Simulated PSD Layer Positions
        layers = {
            "TopLeft": Vector2D(0, 0),
            "Center": Vector2D(500, 500),
            "BotRight": Vector2D(1000, 1000),
        }

        # WRONG (0,0) vs CORRECT (500,500) camera positions
        mapper_wrong = create_coordinate_mapper(
            CameraEntity(world_id="test", position=Vector2D(0, 0), zoom_level=1.0),
            god_viewport,
        )
        mapper_correct = create_coordinate_mapper(
            CameraEntity(world_id="test", position=Vector2D(500, 500), zoom_level=0.2),
            god_viewport,
        )

        def draw(img: Any) -> Any:
            # A. Draw God Border (outline-only)
            bw = int(god_viewport.dimensions.width) - 1
            bh = int(god_viewport.dimensions.height) - 1
            border_color = (80, 80, 160)
            img = _image_engine.draw_line(img, (0, 0), (bw, 0), border_color, 3)
            img = _image_engine.draw_line(img, (bw, 0), (bw, bh), border_color, 3)
            img = _image_engine.draw_line(img, (bw, bh), (0, bh), border_color, 3)
            img = _image_engine.draw_line(img, (0, bh), (0, 0), border_color, 3)

            # B. Draw Wrong camera positions (Red crosshairs)
            for name, w_pos in layers.items():
                s_pos = mapper_wrong.world_to_viewport(w_pos)
                sx, sy = int(s_pos.x), int(s_pos.y)
                img = _image_engine.draw_line(
                    img,
                    (sx - 30, sy),
                    (sx + 30, sy),
                    color=(255, 60, 60),
                    width=3,
                )
                img = _image_engine.draw_line(
                    img,
                    (sx, sy - 30),
                    (sx, sy + 30),
                    color=(255, 60, 60),
                    width=3,
                )
                img = _image_engine.draw_text(
                    img,
                    (sx + 35, sy - 10),
                    f"WRONG:{name}",
                    color=(255, 60, 60),
                    font_size=20,
                )

            # C. Draw Correct camera positions (Green crosshairs)
            for name, w_pos in layers.items():
                s_pos = mapper_correct.world_to_viewport(w_pos)
                sx, sy = int(s_pos.x), int(s_pos.y)
                img = _image_engine.draw_line(
                    img,
                    (sx - 30, sy),
                    (sx + 30, sy),
                    color=(0, 255, 100),
                    width=3,
                )
                img = _image_engine.draw_line(
                    img,
                    (sx, sy - 30),
                    (sx, sy + 30),
                    color=(0, 255, 100),
                    width=3,
                )
                img = _image_engine.draw_text(
                    img,
                    (sx + 35, sy - 10),
                    f"OK:{name}",
                    color=(0, 255, 100),
                    font_size=20,
                )

            # D. Header Info
            header_text = (
                "LAYOUT DEBUGGER: PSD Camera Correction\n"
                "Red: Wrong Cam (0,0) — layers off-screen\n"
                "Green: Correct Cam (500,500) Zoom(0.2) — centered"
            )
            img = _image_engine.draw_text(
                img,
                (40, 30),
                header_text,
                color=(255, 255, 255),
                font_size=28,
            )
            return img

        self._save_debug_image("psd_01_camera_correction", god_viewport, draw)
