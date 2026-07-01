import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    INSTANT_DURATION,
    DEFAULT_FPS,
    MIN_LAYER_DURATION,
    MAX_LAYER_DURATION,
    LAYER_CATEGORIES,
    NARRATIVE_ARCS,
    TEMPERAMENT_STYLES,
)


class TestScriptingConstants(unittest.TestCase):
    def test_required_constants_exist(self):
        self.assertGreater(BRUSH_DURATION, 0)
        self.assertGreater(DRAG_DURATION, 0)
        self.assertGreater(FADE_DURATION, 0)
        self.assertGreaterEqual(INSTANT_DURATION, 0)
        self.assertEqual(DEFAULT_FPS, 24.0)
        self.assertGreater(MIN_LAYER_DURATION, 0)
        self.assertGreater(MAX_LAYER_DURATION, MIN_LAYER_DURATION)

    def test_layer_categories_are_complete(self):
        required = {"BACKGROUND", "SUBJECT", "OVERLAY", "TEXT", "SKETCH"}
        self.assertTrue(required.issubset(set(LAYER_CATEGORIES)))

    def test_narrative_arcs_are_complete(self):
        required = {"BUILDUP", "CLIMAX", "RESOLUTION"}
        self.assertTrue(required.issubset(set(NARRATIVE_ARCS)))

    def test_temperament_styles_include_deliberate(self):
        self.assertIn("DELIBERATE", TEMPERAMENT_STYLES)


if __name__ == "__main__":
    unittest.main()
