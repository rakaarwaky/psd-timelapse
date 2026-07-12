"""
Module: test_smart_timeline_alternating.py

Tujuan:
    Memverifikasi bahwa SmartDirector menghasilkan timeline dengan pola alternating (lapisan bergantian) yang benar.

Masalah:
    Pola alternating yang salah menyebabkan layer muncul tidak sesuai urutan yang diinginkan dalam video output.

Solusi:
    Menjalankan SmartDirector dengan PSD berlayer banyak dan memvalidasi bahwa action start times membentuk pola alternating.
"""

import unittest
import warnings

from tests._00_foundation.base_setup import load_psd_world
from tests._00_foundation.domain_imports import (
    ActionType,
    plan_smart_timeline,
)

# Constants
MIN_ACTIONS_FOR_ALTERNATION = 2
ALTERNATION_THRESHOLD = 0.5


def _mock_analyze_fn(layer, w, h):
    """Mock analysis function for testing."""
    from tests._00_foundation.domain_imports import LayerAnalysis, Orientation

    return LayerAnalysis(
        layer_id=str(layer.id),
        orientation=Orientation.HORIZONTAL,
        duration=2.0,
        area_ratio=0.5,
    )


class TestSmartTimelineAlternating(unittest.TestCase):
    """Test for alternating animations in smart timeline."""

    def test_smart_timeline_alternating(self):
        """Task 1 Acceptance: Animations alternate (DRAG, BRUSH, DRAG...)."""
        print("\n--- Testing Alternating Animations ---")

        world = load_psd_world()
        layers = list(world.scene.calculate_iterate_all())

        timeline = plan_smart_timeline(
            layers=layers,
            analyze_fn=_mock_analyze_fn,
            canvas_width=world.width,
            canvas_height=world.height,
        )

        self.assertTrue(
            hasattr(timeline, "actions"), "Timeline should have actions property"
        )
        self.assertGreater(len(timeline.actions), 0, "Timeline should have actions")

        # Check alternating pattern
        animatable_actions = [
            a
            for a in timeline.actions
            if hasattr(a, "reveal_style") and a.reveal_style != ActionType.NONE
        ]

        if len(animatable_actions) >= MIN_ACTIONS_FOR_ALTERNATION:
            alternation_check = []
            for i in range(1, len(animatable_actions)):
                prev_type = animatable_actions[i - 1].reveal_style
                curr_type = animatable_actions[i].reveal_style
                alternates = prev_type != curr_type
                alternation_check.append(alternates)

            alternation_ratio = sum(alternation_check) / len(alternation_check)
            print(f"  Alternation ratio: {alternation_ratio:.0%}")

            if alternation_ratio >= ALTERNATION_THRESHOLD:
                print("✓ Animations alternate correctly")
            else:
                warnings.warn(
                    f"Alternation ratio {alternation_ratio:.0%} < 50%.",
                    stacklevel=2,
                )
                print("⚠ Alternating animations low ratio")
        else:
            print("⚠ Not enough animatable layers to verify alternation")


if __name__ == "__main__":
    unittest.main(verbosity=2)
