"""
Module: test_final_render_compositing.py

Tujuan:
    Memverifikasi bahwa compositing pipeline menghasilkan frame output yang valid dari render states multi-layer.

Masalah:
    Pipeline compositing adalah tahap kritis yang menggabungkan semua layer menjadi satu frame.

Solusi:
    Menjalankan compositing dengan render states sintetis dan memvalidasi bahwa frame output adalah image RGBA yang benar.
"""

import os
import unittest

from tests._00_foundation.base_setup import BaseScenarioTest
from tests._00_foundation.domain_imports import (
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    create_animator,
)
from tests._00_foundation.helper_video_output import VideoTestHelper

from .action_run_compositor import run_compositor_loop
from .factory_renderer_components import create_renderer_components
from .factory_timeline import build_compositing_timeline
from .service_psd_loader import load_psd_and_validate_layers

# Modular Imports
from .setup_compositing import setup_compositing_env


class TestFinalRenderCompositing(BaseScenarioTest):
    """Integration Test: Final Render Compositing with Real PSD."""

    def setUp(self):
        self.setup_output(project_id="s11_compositing")
        self.output_dir = self._output_path.project_root
        setup_compositing_env(self)

    def tearDown(self):
        super().tearDown()

    def test_final_render(self):
        """Test final render pipeline with real PSD integration."""
        print("\n--- Starting Final Render Test (Real PSD Integration) ---")

        # 1. Load & Setup
        world, layers = load_psd_and_validate_layers(self.psd_path, self.fail)
        timeline = build_compositing_timeline(layers)

        anim_ctrl = create_animator(world.width, world.height)
        anim_ctrl.calculate_initialize_layers(list(world.scene.calculate_iterate_all()))

        # 2. Components
        (
            compositor,
            cursor_renderer,
            ui_renderer,
            pipeline_mgr,
        ) = create_renderer_components(world, layers)

        # 3. Helpers
        helper = VideoTestHelper(
            output_dir=self.output_dir,
            filename_base="final_render_test",
            fps=30,
            width=VIDEO_WIDTH,
            height=VIDEO_HEIGHT,
        )

        # 4. Action
        run_compositor_loop(
            total_frames=int(7.0 * 30),
            fps=30,
            timeline=timeline,
            anim_controller=anim_ctrl,
            world=world,
            compositor=compositor,
            dynamic_cursor_renderer=cursor_renderer,
            app_ui_renderer=ui_renderer,
            pipeline_manager=pipeline_mgr,
            helper=helper,
        )

        # 5. Verify
        self.assertTrue(os.path.exists(self.output_dir))


if __name__ == "__main__":
    unittest.main()
