"""
Module: test_brush_easing.py

Tujuan:
    Memverifikasi bahwa brush layer mendapat easing motion path yang sesuai dengan konfigurasi (ease in/out, bezier).

Masalah:
    Easing yang salah pada brush layer menghasilkan animasi yang terlihat mechanical atau janggal.

Solusi:
    Menjalankan scripting+animator pipeline dengan config easing terkontrol dan memvalidasi kurva yang dihasilkan.
"""

import json
import unittest
from pathlib import Path

from tests._00_foundation.base_setup import BaseScenarioTest
from tests._00_foundation.domain_imports import RenderConfig, SequencingStrategy

from .data_easing_config import (
    ALL_EASINGS,
    FPS,
    SCENE_HEIGHT,
    SCENE_WIDTH,
    TOTAL_DURATION,
)
from .factory_components import create_easing_timeline
from .setup_brush_easing import setup_easing_test_env


class TestBrushEasing(BaseScenarioTest):
    """Brush Reveal Test: Extended Easing Showcase using DirectorEngine."""

    SAMPLE_POINTS = (0.1, 0.25, 0.5, 0.75, 0.9)

    def setUp(self):
        self.setup_output(
            project_id="s09_brush_easing",
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            fps=FPS,
        )
        self.output_dir = self._output_path.project_root
        setup_easing_test_env(self)

    def tearDown(self):
        super().tearDown()

    def _build_easing_profile_report(self) -> dict:
        """Build functional easing profile report for comparison."""
        profiles: dict[str, dict] = {}
        signatures: dict[tuple[float, ...], list[str]] = {}

        for easing in ALL_EASINGS:
            samples = tuple(
                round(float(easing.apply(t)), 6) for t in self.SAMPLE_POINTS
            )
            profiles[easing.value] = {
                "samples": list(samples),
                "start": round(float(easing.apply(0.0)), 6),
                "end": round(float(easing.apply(1.0)), 6),
            }
            signatures.setdefault(samples, []).append(easing.value)

        report = {
            "sample_points": list(self.SAMPLE_POINTS),
            "total_easing_types": len(ALL_EASINGS),
            "unique_signature_count": len(signatures),
            "profiles": profiles,
            "duplicates": {str(k): v for k, v in signatures.items() if len(v) > 1},
        }

        report_path = Path(self.output_dir) / "easing_profile_comparison.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    def test_all_easing_types(self):
        """Compare all easing templates functionally and render showcase output."""
        print("--- Brush Reveal: Extended Easing Showcase ---")
        print(f"Total Easings: {len(ALL_EASINGS)}")
        print(f"Total Duration: {TOTAL_DURATION:.1f}s")
        print(f"Output: {self.output_dir}")

        # 1) Functional comparison report (curve signatures)
        report = self._build_easing_profile_report()
        self.assertEqual(report["total_easing_types"], len(ALL_EASINGS))
        self.assertEqual(
            report["unique_signature_count"],
            len(ALL_EASINGS),
            "Easing signatures must be distinct to validate comparison intent.",
        )

        # Load mock project
        self.engine.load_project("mock_easing_test.psd")

        # Create timeline with all easing actions
        self.engine.timeline = create_easing_timeline()
        self.assertEqual(len(self.engine.timeline.actions), len(ALL_EASINGS))
        timeline_easing_names = {
            str(action.easing_name) for action in self.engine.timeline.actions
        }
        expected_names = {easing.value for easing in ALL_EASINGS}
        self.assertSetEqual(
            timeline_easing_names,
            expected_names,
            "Timeline must cover all easing templates exactly once.",
        )

        # Configure render
        config = RenderConfig(
            output_path=str(self.output_dir / "brush_easing.mp4"),
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            fps=FPS,
            strategy=SequencingStrategy.SEQUENTIAL,
        )

        # Execute render via DirectorEngine
        self.engine.run(config)
        self.assertGreater(
            self.video_port.frame_count,
            0,
            "Render must produce frames for easing comparison showcase.",
        )

        # Update manifest status to success
        if self._output_service and self._output_path:
            self._output_service.update_manifest_status(self._output_path, "success")

        print(f"\nFrames rendered: {self.video_port.frame_count}")
        print("--- Complete ---")


if __name__ == "__main__":
    unittest.main()
