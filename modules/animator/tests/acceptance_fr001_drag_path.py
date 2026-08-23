"""Acceptance test for FR-001: Drag Path Animator.

FRD reference: modules/animator/FRD.md — FR-001.
Business requirement: reproducible keyframes describing continuous movement
from the source direction to the layer's PSD-native destination, with the
final keyframe holding the target position.
"""

import unittest

from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.shared.src.animator.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
    SourceDirectionVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D


class TestAcceptanceFR001DragPathAnimator(unittest.TestCase):
    """FR-001 acceptance: drag motion is continuous and settles natively."""

    def setUp(self):
        self.bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
        self.frame_range = FrameRangeVO(
            start=FrameNumber(10), end=FrameNumber(20)
        )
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
        self.assertEqual(
            frames,
            list(range(self.frame_range.start.value, self.frame_range.end.value + 1)),
        )
        self.assertEqual(len(self.motion), len(self.drag))


if __name__ == "__main__":
    unittest.main()
