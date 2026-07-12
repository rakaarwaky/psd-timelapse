"""
Module: test_smart_render_execution.py

Tujuan:
    Memverifikasi bahwa smart render pipeline berhasil mengeksekusi render seluruh layer dari mock PSD.

Masalah:
    Smart render pipeline melibatkan banyak component; kegagalan satu component bisa silent.

Solusi:
    Menjalankan full pipeline dengan mock infra dan memvalidasi bahwa setiap frame berhasil dirender.
"""

import unittest

from tests._00_foundation.domain_imports import (
    analyze_layer,
    plan_smart_timeline,
)

from .action_smart_render import execute_render_loop
from .factory_smart_pipeline import create_smart_pipeline
from .setup_layer_render import setup_layer_render_env
from .verify_smart_render_output import verify_manifests_and_frames


class TestSmartRenderExecution(unittest.TestCase):
    """Test the full render pipeline integration."""

    def setUp(self):
        """Initialize test environment."""
        setup_layer_render_env(self)

    def tearDown(self):
        """Cleanup output by organizing files."""
        # Fix for "layer_1 exr sequence" failure.
        # We must manually trigger the service cleanup because this test
        # does not inherit from BaseScenarioTest.
        from tests._00_foundation.domain_imports import (  # noqa: PLC0415
            MediaOutputConfig,
            MediaOutputService,
        )

        if hasattr(self, "output_dir") and hasattr(self, "output_path"):
            config = MediaOutputConfig(base_path=str(self.output_dir))
            service = MediaOutputService(config)

            # Re-wrap output path to ensured it's treated as a project/layer root
            # Since setup_layer_render creates it as a root
            service.organize_output_files(self.output_path)

    def test_smart_render_execution(self):
        """Test the full render pipeline with mocked I/O."""
        print("\n=== Smart Render Integration Test ===")

        # 1. Mock Data (Switch to Real PSD)
        from .data_smart_render_mock import load_real_layers_from_psd

        layers = load_real_layers_from_psd()
        from tests._00_foundation.base_setup import PSD_HEIGHT, PSD_WIDTH

        canvas_w, canvas_h = PSD_WIDTH, PSD_HEIGHT

        # 2. Plan Timeline
        timeline = plan_smart_timeline(
            layers=layers,
            analyze_fn=analyze_layer,
            canvas_width=canvas_w,
            canvas_height=canvas_h,
            exclude_bottom_layer=True,  # Fix: Keep bottom layer static
        )

        # 4. Configure Pipeline
        pipeline = create_smart_pipeline(
            canvas_w, canvas_h, str(self.output_dir), self.output_path
        )

        # 5. Execute Render
        total_frames = int(timeline.duration_seconds * 24)

        # We need the real extract function
        from tests._00_foundation.domain_imports import PsdToolsAdapter

        psd_adapter = PsdToolsAdapter()

        def real_get_image(layer):
            # Check if internal_handle exists (it should if loaded via PsdToolsAdapter)
            if hasattr(layer, "metadata") and "image_data" in layer.metadata:
                return layer.metadata["image_data"]
            return None

        manifests = execute_render_loop(
            pipeline, timeline, layers, total_frames, real_get_image
        )

        # 6. Validation
        verify_manifests_and_frames(self, manifests)


if __name__ == "__main__":
    unittest.main()
