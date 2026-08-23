import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.scripting.taxonomy_scripting_vo import OutputPaths


class TestTaxonomyXdgPaths(unittest.TestCase):
    """Test case for verifying XDG standard paths and timestamped naming."""

    def test_manifest_path_default_has_timestamp(self):
        """Verify that manifest_path() generates a path containing a timestamp."""
        path = OutputPaths.manifest_path()
        name = path.name
        self.assertTrue(name.startswith("scripting-manifest-"))
        self.assertTrue(name.endswith(".json"))
        # Timestamp format YYYYMMDD_HHMMSS (15 characters)
        timestamp_part = name[len("scripting-manifest-"):-5]
        self.assertEqual(len(timestamp_part), 15)

    def test_manifest_path_with_explicit_timestamp(self):
        """Verify that manifest_path(timestamp) uses the provided timestamp."""
        timestamp = "20260712_123456"
        path = OutputPaths.manifest_path(timestamp)
        self.assertEqual(path.name, "scripting-manifest-20260712_123456.json")
        self.assertEqual(
            path.parent,
            XDGPaths.data_dir() / "manifest"
        )


if __name__ == "__main__":
    unittest.main()

    def test_psd_output_dir_layout(self):
        """Per-PSD output root lives directly under the XDG data dir."""
        psd_dir = XDGPaths.psd_output_dir("sycan-pants")
        self.assertEqual(
            psd_dir,
            XDGPaths.data_dir() / "sycan-pants",
        )
        # expected substructure created by writers/workspace, not here
        self.assertEqual(psd_dir.name, "sycan-pants")
