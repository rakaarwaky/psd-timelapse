"""
Module: test_center_mapping_1to1.py

Tujuan:
    Memvalidasi pemetaan pusat dunia (world center) ke pusat viewport dengan zoom 1.0.

Masalah:
    Kesalahan pada logika `CoordinateMapper` dapat menyebabkan titik fokus kamera meleset dari koordinat layar yang diharapkan.

Solusi:
    Menggunakan unit test untuk memverifikasi transformasi `world_to_viewport` dan merender visualisasi debugging "God Mode" menggunakan `ImageProcessingPort`.
"""

import unittest

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    CameraEntity,
    CoordinateMapper,
    Rect,
    Vector2,
    ViewportEntity,
)

from .setup_layout import setup_layout_env

_image_engine = Adapter_Pillow_Image()


class TestCenterMapping1To1(unittest.TestCase):
    """Unit Test: Center World maps to Center Viewport (Zoom 1.0) with God Mode."""

    def setUp(self):
        setup_layout_env(self)

    def test_center_mapping_1to1(self) -> None:
        """Test: Center World maps to Center Viewport (Zoom 1.0) with God Mode."""
        # 1. User Camera (Real 1080x1920)
        viewport = ViewportEntity(output_width=1080, output_height=1920)
        camera = CameraEntity(position=Vector2(500, 500), zoom=1.0)
        mapper = CoordinateMapper(camera, viewport)

        # 2. God Camera Setup (Context View)
        # We use a larger canvas to see the 1080x1920 area clearly
        god_viewport = ViewportEntity(output_width=2000, output_height=3500)
        god_camera = CameraEntity(position=Vector2(500, 500), zoom=1.2)
        god_mapper = CoordinateMapper(god_camera, god_viewport)

        world_center = Vector2(500, 500)
        screen_center = mapper.world_to_viewport(world_center)

        self.assertAlmostEqual(screen_center.x, 540.0)
        self.assertAlmostEqual(screen_center.y, 960.0)

        # Visualization using ImageProcessingPort
        from .setup_layout import LayoutVisualizer

        viz = LayoutVisualizer(_image_engine)

        img = _image_engine.create_empty_image(
            god_viewport.dimensions.width,
            god_viewport.dimensions.height,
            color=(20, 20, 25),
            mode="RGB",
        )

        # A. Draw God World Context Grid
        world_bounds = Rect(-200, -200, 1200, 1700)
        img = viz.draw_world_grid(
            img,
            god_mapper,
            world_bounds,
            step=200,
            color=(60, 60, 70),
            label=True,
        )

        # B. Draw God Border (outline-only using lines)
        bw = int(god_viewport.dimensions.width) - 1
        bh = int(god_viewport.dimensions.height) - 1
        border_color = (80, 80, 160)
        img = _image_engine.draw_line(img, (0, 0), (bw, 0), border_color, 3)
        img = _image_engine.draw_line(img, (bw, 0), (bw, bh), border_color, 3)
        img = _image_engine.draw_line(img, (bw, bh), (0, bh), border_color, 3)
        img = _image_engine.draw_line(img, (0, bh), (0, 0), border_color, 3)

        # C. Draw User Camera Frustum (Yellow)
        user_cam_rect = Rect(500 - 540, 500 - 960, 1080, 1920)
        img = viz.draw_frustum(
            img,
            god_mapper,
            user_cam_rect,
            color=(255, 220, 0),
            label="User Viewport (1080x1920)",
        )

        # D. Draw Center Point (Green crosshair with label — BIG)
        god_pt = god_mapper.world_to_viewport(world_center)
        cx, cy = int(god_pt.x), int(god_pt.y)
        img = _image_engine.draw_line(
            img,
            (cx - 60, cy),
            (cx + 60, cy),
            color=(0, 255, 100),
            width=4,
        )
        img = _image_engine.draw_line(
            img,
            (cx, cy - 60),
            (cx, cy + 60),
            color=(0, 255, 100),
            width=4,
        )
        img = _image_engine.draw_text(
            img,
            (cx + 65, cy - 14),
            "Center(500,500)",
            color=(0, 255, 100),
            font_size=28,
        )

        # E. Header Info
        header_text = (
            "LAYOUT DEBUGGER: Center Mapping 1:1\n"
            f"User Cam: Pos(500,500) Zoom(1.0)\n"
            f"Mapping: World(500,500) -> Viewport({int(screen_center.x)},{int(screen_center.y)})"
        )
        img = _image_engine.draw_text(
            img,
            (40, 30),
            header_text,
            color=(255, 255, 255),
            font_size=32,
        )

        self.debug_port.capture_frame(img, name="basic_01_center_mapping")
