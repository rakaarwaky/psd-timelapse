"""Acceptance test for FR-SCRIPTING-002: Extract and Classify layers.

FRD reference: modules/scripting/FRD.md — FR-SCRIPTING-002.
Business requirement: preserve PSD bottom-to-top order, classify each layer
to NONE/BRUSH/DRAG deterministically, keep the background visible for the
whole render.
"""

import unittest
from pathlib import Path

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"
SINGLE_LAYER_FIXTURE = (
    Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"
)

EXPECTED_STYLES = ("none", "brush", "brush", "drag", "brush")


class TestAcceptanceFR002ClassifyLayers(unittest.TestCase):
    """FR-002 acceptance: deterministic semantic classification."""

    def setUp(self):
        self.orchestrator = ScriptingContainer().orchestrator
        layers = self.orchestrator.parse_psd(PsdFilePathVO(value=str(FIXTURE)))
        self.classifications = self.orchestrator.classify_layers(layers)

    def test_fr002_styles_match_business_expectation_in_order(self):
        styles = tuple(c.reveal_style.value for c in self.classifications)
        self.assertEqual(styles, EXPECTED_STYLES)

    def test_fr002_classification_is_deterministic_across_runs(self):
        layers = self.orchestrator.parse_psd(PsdFilePathVO(value=str(FIXTURE)))
        again = self.orchestrator.classify_layers(layers)
        first = [
            (c.category, c.reveal_style.value, c.motion, c.source_direction)
            for c in self.classifications
        ]
        second = [
            (c.category, c.reveal_style.value, c.motion, c.source_direction)
            for c in again
        ]
        self.assertEqual(first, second)

    def test_fr002_background_is_bottom_most_and_style_none(self):
        background = self.classifications[0]
        self.assertEqual(background.reveal_style.value, "none")
        self.assertEqual(background.category, "BACKGROUND")


class TestAcceptanceFR002SingleLayerIsBackground(unittest.TestCase):
    """FR-002 edge case: a one-layer PSD is one background and nothing else."""

    def setUp(self):
        self.orchestrator = ScriptingContainer().orchestrator
        self.layers = self.orchestrator.parse_psd(
            PsdFilePathVO(value=str(SINGLE_LAYER_FIXTURE))
        )

    def test_fr002_one_layer_fixture_yields_exactly_one_layer(self):
        self.assertEqual(len(self.layers), 1)

    def test_fr002_lone_layer_classifies_as_background_with_no_reveal(self):
        (only,) = self.orchestrator.classify_layers(self.layers)
        self.assertEqual(only.category, "BACKGROUND")
        self.assertEqual(only.reveal_style.value, "none")
        self.assertEqual(only.motion, "")
        self.assertEqual(only.source_direction, "")


if __name__ == "__main__":
    unittest.main()
