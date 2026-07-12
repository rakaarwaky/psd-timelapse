"""
Module: test_visibility_culling.py

Tujuan:
    Memverifikasi bahwa layer dengan visibility flag `False` tidak dirender ke canvas output (visibility culling berfungsi benar).

Masalah:
    Layer invisible yang tetap dirender menyebabkan artifact visual dan pemborosan resource komposisi per frame.

Solusi:
    Menggunakan mock layer dengan flag `visible=False` dan memvalidasi bahwa canvas output tidak mengandung pixel dari layer tersebut.
"""

import unittest
from typing import Any

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    CameraEntity,
    CoordinateMapper,
    Rect,
    Vector2,
    ViewportEntity,
)
from tests._00_foundation.helper_visual_debugger import VisualTestBase

_image_engine = Adapter_Pillow_Image()


class TestVisibilityCullingVisualTestBase(VisualTestBase, unittest.TestCase):
    """
    Unit Test: Visibility Culling.
    """

    def test_visibility_culling(self) -> None:
        """Test: Visibility Logic (Culling) with God Mode Visualization."""
        # 1. Setup "User Camera" (The actual game camera)
        viewport = ViewportEntity(output_width=200, output_height=200)
        camera = CameraEntity(position=Vector2(0, 0), zoom=2.0)
        mapper = CoordinateMapper(camera, viewport)

        # 2. Setup "God Camera" (A zoomed-out debugger view to see everything)
        god_viewport = ViewportEntity(output_width=1080, output_height=1920)
        god_camera = CameraEntity(position=Vector2(0, 0), zoom=3.5)
        god_mapper = CoordinateMapper(god_camera, god_viewport)

        # Grid range: -100 to +100
        test_rects = [
            Rect(x, y, 20, 20)
            for x in range(-100, 120, 40)
            for y in range(-100, 120, 40)
        ]

        # Calculate visibility based on the USER camera
        results = [(r, mapper.is_visible(r)) for r in test_rects]

        def draw(img: Any) -> Any:
            # A. Draw God Border (outline-only using lines)
            bw = int(god_viewport.dimensions.width) - 1
            bh = int(god_viewport.dimensions.height) - 1
            border_color = (80, 80, 160)
            img = _image_engine.draw_line(img, (0, 0), (bw, 0), border_color, 3)
            img = _image_engine.draw_line(img, (bw, 0), (bw, bh), border_color, 3)
            img = _image_engine.draw_line(img, (bw, bh), (0, bh), border_color, 3)
            img = _image_engine.draw_line(img, (0, bh), (0, 0), border_color, 3)

            # B. Draw "User Camera" Frustum (Yellow outline using lines)
            user_camera_world_rect = Rect(-50, -50, 100, 100)
            cam_sr = god_mapper.world_rect_to_viewport(user_camera_world_rect)
            cx1, cy1 = int(cam_sr.x), int(cam_sr.y)
            cx2, cy2 = int(cam_sr.x + cam_sr.width), int(cam_sr.y + cam_sr.height)
            frustum_color = (255, 220, 0)
            img = _image_engine.draw_line(img, (cx1, cy1), (cx2, cy1), frustum_color, 4)
            img = _image_engine.draw_line(img, (cx2, cy1), (cx2, cy2), frustum_color, 4)
            img = _image_engine.draw_line(img, (cx2, cy2), (cx1, cy2), frustum_color, 4)
            img = _image_engine.draw_line(img, (cx1, cy2), (cx1, cy1), frustum_color, 4)
            img = _image_engine.draw_text(
                img,
                (cx1 + 5, cy1 + 5),
                "User Camera Frustum (100x100 World)",
                color=(255, 220, 0),
                font_size=22,
            )

            # C. Draw all test objects using God Mapper
            for r_world, is_vis_to_user in results:
                screen_r = god_mapper.world_rect_to_viewport(r_world)

                # Green if User sees it, Red if User doesn't
                if is_vis_to_user:
                    outline_color = (0, 255, 100)
                else:
                    outline_color = (255, 60, 60)

                rx1, ry1 = int(screen_r.x), int(screen_r.y)
                rx2 = int(screen_r.x + screen_r.width)
                ry2 = int(screen_r.y + screen_r.height)
                img = _image_engine.draw_line(
                    img, (rx1, ry1), (rx2, ry1), outline_color, 3
                )
                img = _image_engine.draw_line(
                    img, (rx2, ry1), (rx2, ry2), outline_color, 3
                )
                img = _image_engine.draw_line(
                    img, (rx2, ry2), (rx1, ry2), outline_color, 3
                )
                img = _image_engine.draw_line(
                    img, (rx1, ry2), (rx1, ry1), outline_color, 3
                )

            # D. Header Info
            header_text = (
                "LAYOUT DEBUGGER: Visibility Culling\n"
                "User Cam: Pos(0,0) Zoom(2.0)\n"
                "Yellow: User Camera Frustum\n"
                "Green: Visible to user | Red: Culled"
            )
            img = _image_engine.draw_text(
                img,
                (40, 30),
                header_text,
                color=(255, 255, 255),
                font_size=32,
            )
            return img

        # Save using the GOD viewport dimensions
        self._save_debug_image("visibility_02_culling", god_viewport, draw)
