"""
Module: test_zoom_mapping.py

Tujuan:
    Memvalidasi pemetaan koordinat (mapping) dengan variasi Zoom 2.0.

Masalah:
    Perhitungan skala pada zoom non-1.0 rentan terhadap pergeseran (drift) jika titik anchor atau pivot kamera tidak akurat.

Solusi:
    Memverifikasi transformasi titik dunia ke viewport pada zoom 2.0 dan merender visualisasi "God Mode" untuk melihat area dunia yang tertangkap oleh frustum kamera.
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
from tests._00_foundation.helper_visual_debugger import VisualTestBase

from .setup_layout import LayoutVisualizer

_image_engine = Adapter_Pillow_Image()


class TestZoomMappingVisualTestBase(VisualTestBase, unittest.TestCase):
    """Unit Test: Zoom 2.0 scales distances from center by 2x (God Mode)."""

    def test_zoom_mapping(self) -> None:
        """Test: Zoom 2.0 scales distances from center by 2x (God Mode)."""
        # 1. User Camera (Real 1080x1920)
        viewport = ViewportEntity(output_width=1080, output_height=1920)
        camera = CameraEntity(position=Vector2(0, 0), zoom=2.0)
        mapper = CoordinateMapper(camera, viewport)

        # 2. God Camera (Context View)
        god_viewport = ViewportEntity(output_width=2000, output_height=3500)
        god_camera = CameraEntity(position=Vector2(0, 0), zoom=2.0)
        god_mapper = CoordinateMapper(god_camera, god_viewport)

        world_pos = Vector2(0, 0)
        screen_pos = mapper.world_to_viewport(world_pos)

        # Assertion Logic (User Camera)
        # At zoom 2.0, origin (0,0) should map to viewport center (540, 960)
        self.assertAlmostEqual(screen_pos.x, 540.0)
        self.assertAlmostEqual(screen_pos.y, 960.0)

        viz = LayoutVisualizer(_image_engine)

        def draw(img_obj):
            # A. Draw God Context Grid (brighter than background for visibility)
            world_bounds = Rect(-400, -700, 800, 1400)
            img_obj = viz.draw_world_grid(
                img_obj,
                god_mapper,
                world_bounds,
                step=100,
                color=(60, 60, 70),
                label=True,
            )

            # B. Draw God Border (visible blue outline using lines, no fill)
            bw = int(god_viewport.dimensions.width) - 1
            bh = int(god_viewport.dimensions.height) - 1
            border_color = (80, 80, 160)
            img_obj = _image_engine.draw_line(img_obj, (0, 0), (bw, 0), border_color, 3)
            img_obj = _image_engine.draw_line(
                img_obj, (bw, 0), (bw, bh), border_color, 3
            )
            img_obj = _image_engine.draw_line(
                img_obj, (bw, bh), (0, bh), border_color, 3
            )
            img_obj = _image_engine.draw_line(img_obj, (0, bh), (0, 0), border_color, 3)

            # C. Draw User Camera Frustum (Yellow) — 1080x1920 @ Zoom 2.0 → 540x960 world
            user_world_rect = Rect(-270, -480, 540, 960)
            img_obj = viz.draw_frustum(
                img_obj,
                god_mapper,
                user_world_rect,
                color=(255, 220, 0),
                label="Zoom Frustum (540x960 World)",
            )

            # D. Draw Origin crosshair at (0,0) — LARGE white cross
            origin_god = god_mapper.world_to_viewport(Vector2(0, 0))
            ox, oy = int(origin_god.x), int(origin_god.y)
            img_obj = _image_engine.draw_line(
                img_obj,
                (ox - 60, oy),
                (ox + 60, oy),
                color=(255, 255, 255),
                width=4,
            )
            img_obj = _image_engine.draw_line(
                img_obj,
                (ox, oy - 60),
                (ox, oy + 60),
                color=(255, 255, 255),
                width=4,
            )
            img_obj = _image_engine.draw_text(
                img_obj,
                (ox + 65, oy - 14),
                "Origin(0,0)",
                color=(200, 200, 200),
                font_size=28,
            )

            # E. Draw Target Point at (0,0) — cyan circle around origin to show overlap
            god_pt = god_mapper.world_to_viewport(world_pos)
            tx, ty = int(god_pt.x), int(god_pt.y)
            img_obj = _image_engine.draw_rectangle(
                img_obj,
                top_left=(tx - 30, ty - 30),
                bottom_right=(tx + 30, ty + 30),
                color=(0, 255, 255),
                width=4,
            )
            img_obj = _image_engine.draw_text(
                img_obj,
                (tx + 35, ty + 20),
                "Target(0,0) = Origin",
                color=(0, 255, 255),
                font_size=28,
            )

            # F. Header Info (large font)
            header_text = (
                "LAYOUT DEBUGGER: Zoom Mapping (2.0x)\n"
                "User Cam: Pos(0,0) Zoom(2.0)\n"
                f"Mapping: World(0,0) -> Viewport({int(screen_pos.x)},{int(screen_pos.y)})"
            )
            img_obj = _image_engine.draw_text(
                img_obj,
                (40, 30),
                header_text,
                color=(255, 255, 255),
                font_size=32,
            )
            return img_obj

        # The VisualTestBase._save_debug_image handles the drawing
        self._save_debug_image("basic_02_zoom_mapping", god_viewport, draw)
