"""
Module: test_psd_a3_scenarios.py

Tujuan:
    Menghasilkan 3 output test dengan prefix 'a3': Camera Correction, Auto Layout, dan UI Layout.

Masalah:
    User membutuhkan demonstrasi visual spesifik untuk tiga skenario layout PSD yang berbeda dalam satu file terorganisir.

Solusi:
    Mengonsolidasikan logika dari test_psd_layout_correction dan test_real_psd_via_orchestrator
    serta menambahkan skenario camera correction khusus dalam satu class test.
"""

import os
import unittest
from typing import Any

from tests._00_foundation.base_setup import PSD_PATH
from tests._00_foundation.domain_imports import (
    AdapterPillowUI,
    Adapter_Pillow_Image,
    CameraEntity,
    CoordinateMapper,
    CpuBackendAdapter,
    ProducerEngine,
    PsdToolsAdapter,
    Rect,
    SpatialDimension,
    Vector2,
    Vector2D,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    ViewportEntity,
    create_auto_fit_mapper,
)
from tests._00_foundation.helper_layout_debug_renderer import LayoutDebugRenderer
from tests._00_foundation.helper_visual_debugger import VisualTestBase

_ui_engine = AdapterPillowUI()
_image_engine = Adapter_Pillow_Image()


class TestPsdA3Scenarios(VisualTestBase, unittest.TestCase):
    """Scenario Test: Consolidated A3 Layout Scenarios."""

    def test_a3_01_camera_correction(self) -> None:
        """Scenario 1: Camera Correction.
        Demonstrates mapping a world object to a specific viewport with camera correction.
        Redesigned for professional visual clarity (HUD Style).
        """
        # 1. Setup World & Camera
        # Use 9:16 vertical resolution
        vw, vh = VIDEO_WIDTH, VIDEO_HEIGHT
        viewport = ViewportEntity(output_width=vw, output_height=vh)

        # Focus on (500, 500) in world space, with 2.5x zoom (adjusted for taller view)
        target_world_pos = Vector2(500, 500)
        camera = CameraEntity(position=target_world_pos, zoom=2.5)
        mapper = CoordinateMapper(camera, viewport)

        # The object we want to track/render
        object_rect = Rect(450, 450, 100, 100)  # Centered on our camera focus
        screen_rect = mapper.world_rect_to_viewport(object_rect)

        def draw(img: Any) -> Any:
            # A. Draw Background Grid
            grid_step = 100
            for x in range(0, vw + 1, grid_step):
                img = _image_engine.draw_line(img, (x, 0), (x, vh), (40, 40, 40), 1)
            for y in range(0, vh + 1, grid_step):
                img = _image_engine.draw_line(img, (0, y), (vw, y), (40, 40, 40), 1)

            # B. Draw "Target Locked" HUD
            x1, y1 = int(screen_rect.x), int(screen_rect.y)
            x2 = int(screen_rect.x + screen_rect.width)
            y2 = int(screen_rect.y + screen_rect.height)
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

            # Corners (L-shapes)
            pad = 20
            color_accent = (0, 255, 255)  # Cyan
            # Top Left
            img = _image_engine.draw_line(
                img, (x1 - pad, y1 - pad), (x1 + 20, y1 - pad), color_accent, 3
            )
            img = _image_engine.draw_line(
                img, (x1 - pad, y1 - pad), (x1 - pad, y1 + 20), color_accent, 3
            )
            # Top Right
            img = _image_engine.draw_line(
                img, (x2 + pad, y1 - pad), (x2 - 20, y1 - pad), color_accent, 3
            )
            img = _image_engine.draw_line(
                img, (x2 + pad, y1 - pad), (x2 + pad, y1 + 20), color_accent, 3
            )
            # Bottom Left
            img = _image_engine.draw_line(
                img, (x1 - pad, y2 + pad), (x1 + 20, y2 + pad), color_accent, 3
            )
            img = _image_engine.draw_line(
                img, (x1 - pad, y2 + pad), (x1 - pad, y2 - 20), color_accent, 3
            )
            # Bottom Right
            img = _image_engine.draw_line(
                img, (x2 + pad, y2 + pad), (x2 - 20, y2 + pad), color_accent, 3
            )
            img = _image_engine.draw_line(
                img, (x2 + pad, y2 + pad), (x2 + pad, y2 - 20), color_accent, 3
            )

            # Center Crosshair
            img = _image_engine.draw_line(
                img, (cx - 15, cy), (cx + 15, cy), color_accent, 2
            )
            img = _image_engine.draw_line(
                img, (cx, cy - 15), (cx, cy + 15), color_accent, 2
            )

            # Fill Area
            img = _image_engine.draw_rectangle(
                img, (x1, y1), (x2, y2), (0, 255, 255, 30), (0, 255, 255, 80), 1
            )

            # C. Informational Labels
            img = _image_engine.draw_text(
                img, (50, 60), "SCENARIO 1: CAMERA CORRECTION", (255, 255, 255), 40
            )
            img = _image_engine.draw_text(
                img,
                (50, 110),
                f"WORLD TARGET: {object_rect.x}, {object_rect.y} (100x100)",
                (0, 255, 255),
                24,
            )
            img = _image_engine.draw_text(
                img,
                (50, 145),
                f"CAMERA CENTER: {camera.position} | ZOOM: {camera.zoom}x",
                (200, 200, 200),
                24,
            )

            # Label the viewport space near the target
            img = _image_engine.draw_text(
                img,
                (x1, y2 + 40),
                f"VIEWPORT POSITION: {x1}, {y1}",
                (255, 255, 255),
                18,
            )

            # Decorative Scale at the bottom
            scale_y = vh - 100
            img = _image_engine.draw_line(
                img, (50, scale_y), (450, scale_y), (200, 200, 200), 2
            )
            img = _image_engine.draw_text(
                img, (50, scale_y + 10), "0px", (150, 150, 150), 12
            )
            img = _image_engine.draw_text(
                img, (430, scale_y + 10), "400px", (150, 150, 150), 12
            )

            return img

        self._save_debug_image("a3_01_camera_correction", viewport, draw)

    def test_a3_02_auto_layout(self) -> None:
        """Scenario 2: Auto Layout.
        Uses ProducerEngine and coordinate mapping to auto-fit a real PSD.
        """
        psd_path = str(PSD_PATH.resolve())
        if not os.path.exists(psd_path):
            self.skipTest("PSD file not found")

        # Configuration & Orchestration
        psd_port = PsdToolsAdapter()
        engine = ProducerEngine(psd_port=psd_port)
        world = engine.load_psd(psd_path)

        viewport = ViewportEntity(1080, 1920)
        mapper = create_auto_fit_mapper(world, viewport, padding=0.1)

        backend = CpuBackendAdapter()
        renderer = LayoutDebugRenderer(world, mapper, backend)

        def draw(img: Any) -> Any:
            img = renderer.draw(img)
            # Add Header
            img = _image_engine.draw_text(
                img,
                (50, 50),
                "A3_02: AUTO LAYOUT (REAL PSD)",
                color=(255, 255, 255),
                font_size=40,
            )
            return img

        self._save_debug_image("a3_02_real_autolayout", viewport, draw)

    def test_a3_03_ui_layout(self) -> None:
        """Scenario 3: Photoshop UI Layout.
        Renders the Photoshop iPad-style layers panel.
        """
        viewport = ViewportEntity(
            id="ps_ui",
            position=Vector2D(0, 0),
            dimensions=SpatialDimension(
                width=VIDEO_WIDTH, height=VIDEO_HEIGHT, depth=0, unit="px"
            ),
            zoom_level=1.0,
            coordinate_space="screen",
            constraints=[],
            children=[],
        )

        mock_layers = [
            {"name": "Background", "visible": True, "locked": True},
            {"name": "Sketch Layer", "visible": True, "locked": False},
            {"name": "Color Group", "visible": True, "locked": False, "type": "group"},
            {"name": "Hidden Details", "visible": False, "locked": False},
        ]
        active_layer_idx = 1

        def draw(img: Any) -> Any:
            from PIL import ImageDraw

            draw_obj = ImageDraw.Draw(img)

            # Draw UI Panel
            _ui_engine.draw(draw_obj, img, mock_layers, active_layer_idx)

            # Header
            img = _image_engine.draw_text(
                img,
                (50, 50),
                "A3_03: PHOTOSHOP UI LAYOUT",
                color=(255, 255, 255),
                font_size=40,
            )
            return img

        self._save_debug_image("a3_03_photoshop_ui_layout", viewport, draw)


if __name__ == "__main__":
    unittest.main()
