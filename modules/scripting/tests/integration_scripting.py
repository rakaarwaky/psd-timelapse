"""Integration tests for the single Scripting main-stream pipeline."""

import itertools
import json
import tempfile
import unittest
from pathlib import Path

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_scripting_constant import (
    HOLD_AFTER_REVEAL_SECONDS,
)

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"
HOLD_FRAMES = int(HOLD_AFTER_REVEAL_SECONDS * 30)


class TestScriptingMainStream(unittest.TestCase):
    """Verify PSD → manifest through the only Scripting agent."""

    def test_container_wires_one_orchestrator(self):
        """Verify the container exposes exactly the P0 collaborators."""
        container = ScriptingContainer()
        self.assertIsNotNone(container.orchestrator)
        self.assertIsNotNone(container.psd_adapter)
        self.assertIsNotNone(container.classify_layer)
        self.assertIsNotNone(container.create_scripting_manifest)
        self.assertFalse(hasattr(container, "create_timeline"))

    def test_fixture_manifest_preserves_order_and_sequential_ranges(self):
        """Verify layer order, sequential ranges, and animation categories."""
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            path = container.orchestrator.orchestrate(
                PsdFilePathVO(value=str(FIXTURE)),
                output_path=ManifestPathVO(
                    value=str(Path(directory) / "manifest.json")
                ),
            )
            payload = json.loads(Path(path.value).read_text(encoding="utf-8"))

        self.assertEqual(
            [layer["name"] for layer in payload["layers"]],
            [
                "mockup only hoodie",
                "design left",
                "design right",
                "design center",
                "rhinestone",
            ],
        )
        ranges = [tuple(layer["visible_range"]) for layer in payload["layers"]]
        self.assertEqual(ranges[0][0], 0)

        for previous, current in itertools.pairwise(ranges[1:]):
            # Adjacent animated shots are separated by the shot-transition
            # hold (FR-SCRIPTING-003), not by zero distance.
            self.assertEqual(current[0], previous[1] + HOLD_FRAMES)

        animated = payload["layers"][1:]
        self.assertTrue(
            all(layer["animation_type"] in {"brush", "drag"} for layer in animated)
        )
        self.assertEqual(payload["layers"][0]["animation_type"], "none")

    def test_missing_input_fails_before_manifest_write(self):
        """Verify a missing PSD input fails without writing the manifest."""
        container = ScriptingContainer()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "manifest.json"
            input_vo = PsdFilePathVO(value=str(Path(directory) / "missing.psd"))
            output_vo = ManifestPathVO(value=str(output))
            with self.assertRaises(FileNotFoundError):
                container.orchestrator.orchestrate(
                    input_vo,
                    output_path=output_vo,
                )
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
