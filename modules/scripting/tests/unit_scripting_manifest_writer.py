"""Unit tests for CapabilitiesScriptingManifestWriter behavior."""

import json
import os
import tempfile
import unittest

from modules.scripting.src.capabilities_scripting_manifest_writer import (
    CapabilitiesScriptingManifestWriter,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity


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


if __name__ == "__main__":
    unittest.main()
