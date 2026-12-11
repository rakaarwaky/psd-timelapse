"""Acceptance test for FR-001: Drag Path Animator.

FRD reference: modules/animator/FRD.md — FR-001.
Business requirement: reproducible keyframes describing continuous movement
from the source direction to the layer's PSD-native destination, with the
final keyframe holding the target position.
"""

import unittest

from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
    SourceDirectionVO,
)
from modules.shared.src.taxonomy_common_vo import Rect2D


class TestAcceptanceFR001DragPathAnimator(unittest.TestCase):
    """FR-001 acceptance: drag motion is continuous and settles natively."""

    def setUp(self):
        self.bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
        self.frame_range = FrameRangeVO(start=FrameNumber(10), end=FrameNumber(20))
        self.motion, self.drag = DragPathAnimator.generate_drag_path(
            SourceDirectionVO("left"), self.bounds, self.frame_range
        )

    def test_fr001_final_keyframe_holds_psd_native_center(self):
        target_x = self.bounds.x + self.bounds.width / 2.0
        target_y = self.bounds.y + self.bounds.height / 2.0
        last = self.drag[-1]
        self.assertEqual((last.x, last.y), (target_x, target_y))

        # hold: every frame at/after the end keeps the settled position
        settled = [k for k in self.drag if k.frame >= self.frame_range.end.value]
        self.assertTrue(all(k.x == target_x and k.y == target_y for k in settled))

    def test_fr001_movement_starts_from_selected_source_edge(self):
        first = self.drag[0]
        margin = max(50.0, self.bounds.width)
        self.assertLess(first.x, self.bounds.x - margin + 1.0)

    def test_fr001_keyframes_cover_every_frame_exactly_once(self):
        frames = [k.frame for k in self.drag]
        expected = list(
            range(
                self.frame_range.start.value - 1, self.frame_range.end.value + 1
            )
        )
        self.assertEqual(frames, expected)
        self.assertEqual(len(self.motion), len(self.drag))

    def test_fr001_lead_in_holds_off_screen_source_point(self):
        """The frame before the window holds the off-screen source pose."""
        lead_in = self.drag[0]
        self.assertEqual(lead_in.frame, self.frame_range.start.value - 1)
        # The off-screen source x is left of the layer's left edge by the margin.
        margin = max(50.0, self.bounds.width)
        self.assertLess(lead_in.x, self.bounds.x - margin + 1.0)
        self.assertEqual(self.motion[0].frame, lead_in.frame)


if __name__ == "__main__":
    unittest.main()
