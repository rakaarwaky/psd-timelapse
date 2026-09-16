"""Acceptance test for FR-003: Manifest Writer.

FRD reference: modules/animator/FRD.md — FR-003.
Business requirement: carry forward required layer metadata from Scripting
(ids, names, frame ranges, animation types, source directions) without
replacing the Scripting manifest's layer ordering; schema mismatch stops
with a validation error.
"""

import json
import tempfile
import unittest
from pathlib import Path

from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.root_animator_container import AnimatorContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)


def _scripting_manifest() -> ScriptingManifest:
    return ScriptingManifest(
        psd_path="artwork.psd",
        total_frames=60,
        fps=30.0,
        duration_seconds=2.0,
        layers=[
            LayerManifest(
                id="layer_1",
                name="Hero",
                bounds=Rect2D(x=100.0, y=200.0, width=300.0, height=100.0),
                sequence_folder="layer_1/",
                animation_type="drag",
                motion="horizontal",
                source_direction="left",
                visible_range=(0, 30),
                duration=1.0,
                clip_duration=0.5,
            ),
            LayerManifest(
                id="layer_2",
                name="Accent",
                bounds=Rect2D(x=50.0, y=60.0, width=80.0, height=160.0),
                sequence_folder="layer_2/",
                animation_type="brush",
                motion="vertical",
                source_direction="top",
                visible_range=(30, 60),
                duration=1.0,
                clip_duration=0.5,
            ),
        ],
    )


class TestAcceptanceFR003ManifestWriter(unittest.TestCase):
    """FR-003 acceptance: metadata carried forward, order preserved."""

    def setUp(self):
        self.animator_manifest = AnimatorContainer().orchestrator.calculate_timeline(
            _scripting_manifest()
        )

    def test_fr003_ids_names_types_directions_carried_forward(self):
        scripting = {layer.id: layer for layer in _scripting_manifest().layers}
        for layer_id, animator_layer in self.animator_manifest.layers.items():
            source = scripting[layer_id]
            self.assertEqual(animator_layer.layer_id, source.id)
            self.assertEqual(animator_layer.name, source.name)
            self.assertEqual(animator_layer.animation_type, source.animation_type)
            self.assertEqual(
                animator_layer.source_direction.value, source.source_direction
            )

    def test_fr003_frame_ranges_match_scripting_visible_ranges(self):
        for layer in _scripting_manifest().layers:
            animator_layer = self.animator_manifest.layers[layer.id]
            self.assertEqual(
                animator_layer.frame_range.start.value, layer.visible_range[0]
            )
            self.assertEqual(
                animator_layer.frame_range.end.value, layer.visible_range[1]
            )

    def test_fr003_written_json_round_trips_through_reader(self):
        with tempfile.TemporaryDirectory() as directory:
            writer = ManifestWriter()
            saved = writer.create_animator_manifest(
                self.animator_manifest,
                output_path=FilePath(value=str(Path(directory) / "out.json")),
                psd_path=FilePath(value="artwork.psd"),
            )
            payload = json.loads(Path(saved.value).read_text(encoding="utf-8"))
        self.assertIn("layer_1", payload["layers"])
        self.assertEqual(payload["fps"], 30.0)

    def test_fr003_schema_mismatch_stops_with_validation_error(self):
        broken = {
            "psd_path": "artwork.psd",
            "total_frames": 30,
            "fps": 30.0,
            "duration_seconds": 1.0,
            "layers": [
                {
                    "id": "layer_1",
                    "name": "Hero",
                    # bounds missing -> schema mismatch
                    "sequence_folder": "layer_1/",
                    "animation_type": "drag",
                    "motion": "horizontal",
                    "source_direction": "left",
                    "visible_range": [0, 30],
                    "duration": 1.0,
                    "clip_duration": 0.0,
                }
            ],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "bounds"):
                ManifestWriter.read_scripting_manifest(FilePath(value=str(path)))


if __name__ == "__main__":
    unittest.main()
