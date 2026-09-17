"""Unit tests for CapabilitiesScriptingManifestWriter behavior."""

import json
import os
import tempfile
import unittest

from modules.scripting.src.capabilities_scripting_manifest_writer import (
    CapabilitiesScriptingManifestWriter,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    RevealStyleVO,
    TimelineAction,
)


class TestInfrastructureManifestWriter(unittest.TestCase):
    """Tests manifest naming, content, and overwrite behavior."""

    def setUp(self):
        self.writer = CapabilitiesScriptingManifestWriter()
        self.timeline = TimelineEntity(actions=[])
        self.layer_bounds = {}

    def test_generate_manifest_with_psd_path(self):
        """Should populate psd_path in ScriptingManifest."""
        psd_path = "/path/to/my_artwork.psd"
        manifest = self.writer.generate_manifest(
            self.timeline, layer_bounds=self.layer_bounds, psd_path=psd_path
        )
        self.assertEqual(manifest.psd_path, psd_path)

        # Check serialization contains psd_path at the top (first key)
        json_data = json.loads(manifest.to_json())
        self.assertEqual(json_data["psd_path"], psd_path)
        keys = list(json_data.keys())
        self.assertEqual(keys[0], "psd_path")

    def test_create_scripting_manifest_with_psd_path_filename(self):
        """Should save manifest using PSD filename and overwrite existing file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            psd_path = "/some/directory/cool_drawing.psd"
            manifest = self.writer.generate_manifest(
                self.timeline, layer_bounds=self.layer_bounds, psd_path=psd_path
            )

            # Save manifest using directory as output_path
            dest_dir = FilePath(value=tmpdir)
            saved_path = self.writer.create_scripting_manifest(
                manifest, output_path=dest_dir, psd_path=psd_path
            )

            expected_filename = "scripting-manifest-cool_drawing.json"
            self.assertEqual(os.path.basename(saved_path.value), expected_filename)
            self.assertTrue(os.path.exists(saved_path.value))

            # Verify contents
            with open(saved_path.value, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["psd_path"], psd_path)

            # Test overwrite
            new_manifest = ScriptingManifest(
                psd_path=psd_path,
                total_frames=999,
                fps=30.0,
                duration_seconds=0.0,
                layers=(),
            )
            saved_path_again = self.writer.create_scripting_manifest(
                new_manifest, output_path=dest_dir, psd_path=psd_path
            )

            self.assertEqual(saved_path_again.value, saved_path.value)
            with open(saved_path.value, "r", encoding="utf-8") as f:
                data_again = json.load(f)
            self.assertEqual(data_again["total_frames"], 999)


class TestManifestNameIsCanonical(unittest.TestCase):
    """The character cap is display-only; names stay canonical upstream (X-C4)."""

    def test_manifest_keeps_a_name_past_the_display_cap(self):
        """A 64-char PSD name reaches the manifest untouched."""
        long_name = "brush-stroke-outline-for-the-front-hoodie-print-panel-0123456789"
        timeline = TimelineEntity(
            actions=[
                TimelineAction(
                    layer_id="l1",
                    start_time=0.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                )
            ]
        )
        manifest = CapabilitiesScriptingManifestWriter().generate_manifest(
            timeline,
            layer_bounds={"l1": Rect2D(x=0.0, y=0.0, width=100.0, height=80.0)},
            layer_names={"l1": long_name},
        )
        self.assertEqual(manifest.layers[0].name, long_name)

    def test_layer_vo_display_name_is_not_truncated(self):
        """The VO trims whitespace only, leaving one owner for the cap."""
        long_name = "brush-stroke-outline-for-the-front-hoodie-print-panel-0123456789"
        layer = LayerVO(LayerId("l1"), f"  {long_name}  ")
        self.assertEqual(layer.display_name, long_name)


if __name__ == "__main__":
    unittest.main()
