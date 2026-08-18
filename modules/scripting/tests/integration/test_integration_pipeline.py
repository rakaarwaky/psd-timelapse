"""Integration tests for the single Scripting main-stream pipeline."""

import json
import tempfile
import unittest
from pathlib import Path

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)

FIXTURE = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")


class TestScriptingMainStream(unittest.TestCase):
    """Verify PSD → manifest through the only Scripting agent."""

    def test_container_wires_one_orchestrator(self):
        container = ScriptingContainer()
        self.assertIsNotNone(container.orchestrator)
        self.assertIsNotNone(container.psd_port)
        self.assertIsNotNone(container.classify_layer)
        self.assertIsNotNone(container.save_manifest)
        self.assertIsNotNone(container.command)
        self.assertFalse(hasattr(container, "create_timeline"))

    def test_fixture_manifest_preserves_order_and_sequential_ranges(self):
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            path = container.orchestrator.orchestrate(
                PsdFilePathVO(value=str(FIXTURE)),
                output_path=ManifestPathVO(value=str(Path(directory) / "manifest.json")),
            )
            payload = json.loads(Path(path.value).read_text(encoding="utf-8"))

        self.assertEqual(
            [layer["name"] for layer in payload["layers"]],
            ["mockup only hoodie", "design left", "design right", "design center"],
        )
        ranges = [tuple(layer["visible_range"]) for layer in payload["layers"]]
        self.assertEqual(ranges[0][0], 0)
        self.assertEqual(ranges[0][1], payload["total_frames"])
        for previous, current in zip(ranges[1:], ranges[2:]):
            self.assertEqual(previous[1], current[0])

        animated = payload["layers"][1:]
        self.assertTrue(all(layer["animation_type"] in {"brush", "drag"} for layer in animated))
        self.assertEqual(payload["layers"][0]["animation_type"], "none")

    def test_missing_input_fails_before_manifest_write(self):
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "manifest.json"
            with self.assertRaises(FileNotFoundError):
                container.orchestrator.orchestrate(
                    PsdFilePathVO(value=str(Path(directory) / "missing.psd")),
                    output_path=ManifestPathVO(value=str(output)),
                )
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
