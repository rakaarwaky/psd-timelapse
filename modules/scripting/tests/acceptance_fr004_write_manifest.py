"""Acceptance test for FR-SCRIPTING-004: Write a manifest.

FRD reference: modules/scripting/FRD.md — FR-SCRIPTING-004.
Business requirement: persist valid JSON containing PSD information and
layer metadata, sufficient for downstream stages to answer which layers
are visible at any frame without re-reading PSD semantics.
"""

import json
import tempfile
import unittest
from pathlib import Path

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"

REQUIRED_LAYER_FIELDS = (
    "id",
    "name",
    "bounds",
    "visible",
    "animation_type",
    "motion",
    "source_direction",
    "visible_range",
    "duration",
    "clip_duration",
)


class TestAcceptanceFR004WriteManifest(unittest.TestCase):
    """FR-004 acceptance: the manifest is self-sufficient JSON on disk."""

    def setUp(self):
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            path = container.orchestrator.orchestrate(
                PsdFilePathVO(value=str(FIXTURE)),
                output_path=ManifestPathVO(value=str(Path(directory) / "m.json")),
            )
            self.manifest_path = Path(path.value)
            raw = self.manifest_path.read_text(encoding="utf-8")
        self.payload = json.loads(raw)

    def test_fr004_manifest_is_valid_json_with_header_facts(self):
        self.assertEqual(self.payload["fps"], 30.0)
        self.assertTrue(str(FIXTURE).endswith(self.payload["psd_path"].split("/")[-1]))
        self.assertIn("total_frames", self.payload)
        self.assertIn("duration_seconds", self.payload)

    def test_fr004_every_layer_carries_full_contract_fields(self):
        for layer in self.payload["layers"]:
            for field in REQUIRED_LAYER_FIELDS:
                self.assertIn(field, layer, f"{layer.get('id')}: missing {field}")

    def test_fr004_visibility_answerable_per_frame_without_psd(self):
        by_id = {layer["id"]: layer for layer in self.payload["layers"]}
        probes = {
            "frame 0: bg only during intro": (0, {"layer_1"}),
            "frame 45: bg + first brush": (45, {"layer_1", "layer_2"}),
            "frame 180: bg + second brush": (180, {"layer_1", "layer_3"}),
            "frame 261: hold gap — no design range active": (261, {"layer_1"}),
            "frame 300: bg + drag": (300, {"layer_1", "layer_4"}),
            "frame 450: bg + rhinestone brush": (450, {"layer_1", "layer_5"}),
        }
        for label, (frame, expected) in probes.items():
            visible = {
                layer_id
                for layer_id, layer in by_id.items()
                if layer["visible_range"][0] <= frame < layer["visible_range"][1]
            }
            self.assertEqual(visible, expected, label)


if __name__ == "__main__":
    unittest.main()
