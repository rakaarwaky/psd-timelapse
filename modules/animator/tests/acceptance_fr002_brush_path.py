"""Acceptance test for FR-002: Brush Path Animator.

FRD reference: modules/animator/FRD.md — FR-002.
Business requirement: pressure progresses monotonically from unrevealed to
fully revealed while artwork alpha remains full (opacity 1.0); missing or
invalid paths fall back along the object's longest axis.
"""

import unittest

from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.taxonomy_animator_constant import OPACITY_FULL
from modules.animator.src.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
)
from modules.shared.src.taxonomy_common_vo import Rect2D


class TestAcceptanceFR002BrushPathAnimator(unittest.TestCase):
    """FR-002 acceptance: deterministic monotonic reveal along longest axis."""

    def setUp(self):
        self.wide = Rect2D(x=100.0, y=200.0, width=500.0, height=100.0)
        self.tall = Rect2D(x=100.0, y=200.0, width=100.0, height=500.0)
        self.frame_range = FrameRangeVO(start=FrameNumber(0), end=FrameNumber(10))

    def test_fr002_pressure_monotonic_from_zero_to_full(self):
        _, brush = BrushPathAnimator.generate_brush_path(self.wide, self.frame_range)
        pressures = [item.pressure for item in brush]
        self.assertEqual(pressures, sorted(pressures))
        self.assertEqual(pressures[0], 0.0)
        self.assertEqual(pressures[-1], 1.0)

    def test_fr002_opacity_full_after_first_frame(self):
        """First on-screen frame is dimmed to REVEAL_FIRST_FRAME_OPACITY;
        all subsequent motion keyframes stay at full opacity."""
        from modules.animator.src.taxonomy_animator_constant import (
            REVEAL_FIRST_FRAME_OPACITY,
        )

        motion, brush = BrushPathAnimator.generate_brush_path(
            self.wide, self.frame_range
        )
        # Brush keyframes keep full opacity throughout.
        self.assertTrue(all(item.opacity == OPACITY_FULL for item in brush))
        # The very first on-screen frame (frame 0 of this fixture) is dimmed
        # so the spawn does not flash bright; the rest stay at full opacity.
        first = motion[0]
        if first.frame == 0:
            self.assertEqual(first.opacity, REVEAL_FIRST_FRAME_OPACITY)
        else:
            self.assertEqual(first.opacity, OPACITY_FULL)
        self.assertTrue(all(item.opacity == OPACITY_FULL for item in motion[1:]))

    def test_fr002_sweep_follows_longest_axis(self):
        horizontal_motion, _ = BrushPathAnimator.generate_brush_path(
            self.wide, self.frame_range
        )
        self.assertEqual(
            (horizontal_motion[0].x, horizontal_motion[0].y), (100.0, 250.0)
        )
        self.assertEqual(
            (horizontal_motion[-1].x, horizontal_motion[-1].y), (600.0, 250.0)
        )

        vertical_motion, _ = BrushPathAnimator.generate_brush_path(
            self.tall, self.frame_range
        )
        self.assertEqual((vertical_motion[0].x, vertical_motion[0].y), (150.0, 200.0))
        self.assertEqual((vertical_motion[-1].x, vertical_motion[-1].y), (150.0, 700.0))

    def test_fr002_output_is_deterministic_across_runs(self):
        first = BrushPathAnimator.generate_brush_path(self.wide, self.frame_range)
        second = BrushPathAnimator.generate_brush_path(self.wide, self.frame_range)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
