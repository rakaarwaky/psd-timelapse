"""
Module: test_rect_mapping.py

Tujuan:
    Memverifikasi bahwa mapping koordinat persegi panjang (rect) layer PSD ke koordinat canvas output menghasilkan bounding box yang akurat.

Masalah:
    Rect mapping yang salah menyebabkan layer muncul di posisi atau ukuran yang berbeda dari PSD asli, yang langsung mempengaruhi output visual.

Solusi:
    Menggunakan dataclass mock layer dengan koordinat diketahui dan memvalidasi bahwa kalkulasi mapping menghasilkan rect yang benar dalam koordinat output.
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


class TestRectMappingVisualTestBase(VisualTestBase, unittest.TestCase):
    """
    Unit Test: Bounding Box Mapping.
    """

    def test_rect_mapping(self) -> None:
        """Test: Mapping Rect (Bounding Box) with God Mode."""

        # 1. User Camera Setup
        viewport = ViewportEntity(output_width=100, output_height=100)
        camera = CameraEntity(position=Vector2(0, 0), zoom=1.0)
        mapper = CoordinateMapper(camera, viewport)

        # 2. God Camera Setup
        god_viewport = ViewportEntity(output_width=1080, output_height=1920)
        god_camera = CameraEntity(position=Vector2(0, 0), zoom=8.0)
        god_mapper = CoordinateMapper(god_camera, god_viewport)

        world_rect = Rect(-5, -5, 10, 10)

        # Functional assertion: checks the USER mapper logic
        # Rect centered at origin -> screen center (50,50) offset by -5 = 45
        screen_rect = mapper.world_rect_to_viewport(world_rect)
        self.assertAlmostEqual(screen_rect.x, 45.0)
        self.assertAlmostEqual(screen_rect.width, 10.0)

        def draw(img: Any) -> Any:
            # A. Draw God Border (outline-only using lines)
            bw = int(god_viewport.dimensions.width) - 1
            bh = int(god_viewport.dimensions.height) - 1
            border_color = (80, 80, 160)
            img = _image_engine.draw_line(img, (0, 0), (bw, 0), border_color, 3)
            img = _image_engine.draw_line(img, (bw, 0), (bw, bh), border_color, 3)
            img = _image_engine.draw_line(img, (bw, bh), (0, bh), border_color, 3)
            img = _image_engine.draw_line(img, (0, bh), (0, 0), border_color, 3)

            # B. Draw User Camera Frustum (Yellow outline)
            user_cam_rect = Rect(-50, -50, 100, 100)
            god_cam_rect = god_mapper.world_rect_to_viewport(user_cam_rect)
            cx1, cy1 = int(god_cam_rect.x), int(god_cam_rect.y)
            cx2 = int(god_cam_rect.x + god_cam_rect.width)
            cy2 = int(god_cam_rect.y + god_cam_rect.height)
            frustum_color = (255, 220, 0)
            img = _image_engine.draw_line(img, (cx1, cy1), (cx2, cy1), frustum_color, 4)
            img = _image_engine.draw_line(img, (cx2, cy1), (cx2, cy2), frustum_color, 4)
            img = _image_engine.draw_line(img, (cx2, cy2), (cx1, cy2), frustum_color, 4)
            img = _image_engine.draw_line(img, (cx1, cy2), (cx1, cy1), frustum_color, 4)
            img = _image_engine.draw_text(
                img,
                (cx1 + 5, cy1 + 5),
                "User Camera (100x100 World)",
                color=(255, 220, 0),
                font_size=22,
            )

            # C. Draw The Test Object (Cyan outline — Mapped to God View)
            god_obj_rect = god_mapper.world_rect_to_viewport(world_rect)
            ox1, oy1 = int(god_obj_rect.x), int(god_obj_rect.y)
            ox2 = int(god_obj_rect.x + god_obj_rect.width)
            oy2 = int(god_obj_rect.y + god_obj_rect.height)
            obj_color = (0, 255, 255)
            img = _image_engine.draw_line(img, (ox1, oy1), (ox2, oy1), obj_color, 4)
            img = _image_engine.draw_line(img, (ox2, oy1), (ox2, oy2), obj_color, 4)
            img = _image_engine.draw_line(img, (ox2, oy2), (ox1, oy2), obj_color, 4)
            img = _image_engine.draw_line(img, (ox1, oy2), (ox1, oy1), obj_color, 4)
            img = _image_engine.draw_text(
                img,
                (ox2 + 10, oy1),
                f"Rect(-5,-5,10,10) -> Screen({int(screen_rect.x)},{int(screen_rect.y)})",
                color=(0, 255, 255),
                font_size=22,
            )

            # D. Draw Origin crosshair
            origin_god = god_mapper.world_to_viewport(Vector2(0, 0))
            oxx, oyy = int(origin_god.x), int(origin_god.y)
            img = _image_engine.draw_line(
                img,
                (oxx - 40, oyy),
                (oxx + 40, oyy),
                color=(255, 255, 255),
                width=3,
            )
            img = _image_engine.draw_line(
                img,
                (oxx, oyy - 40),
                (oxx, oyy + 40),
                color=(255, 255, 255),
                width=3,
            )
            img = _image_engine.draw_text(
                img,
                (oxx + 45, oyy - 14),
                "Origin(0,0)",
                color=(200, 200, 200),
                font_size=24,
            )

            # E. Header Info
            header_text = (
                "LAYOUT DEBUGGER: Rect Mapping\n"
                "User Cam: Pos(0,0) Zoom(1.0)\n"
                "Yellow: User Camera (100x100)\n"
                "Cyan: Test Rect (10x10 World)"
            )
            img = _image_engine.draw_text(
                img,
                (40, 30),
                header_text,
                color=(255, 255, 255),
                font_size=32,
            )
            return img

        self._save_debug_image("visibility_01_rect_mapping", god_viewport, draw)
