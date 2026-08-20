"""Tests for active Scripting constants."""

import unittest

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    DEFAULT_FPS,
    DRAG_DURATION,
)


class TestScriptingConstants(unittest.TestCase):
    """Verify constants required by the active pipeline."""

    def test_active_animation_durations_are_positive(self):
        self.assertGreater(BRUSH_DURATION, 0)
        self.assertGreater(DRAG_DURATION, 0)

    def test_default_fps_is_product_default(self):
        self.assertEqual(DEFAULT_FPS, 30.0)


if __name__ == "__main__":
    unittest.main()
