"""Acceptance test for FR-SCRIPTING-001: Read and validate one PSD.

FRD reference: modules/scripting/FRD.md — FR-SCRIPTING-001.
Business requirement: accept one .psd input, reject missing or unsupported
files, expose document dimensions, layer count, layer names, visibility,
bounds, and top-level ordering.
"""

import unittest
from pathlib import Path
from unittest.mock import patch

from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


class TestAcceptanceFR001ReadAndValidatePsd(unittest.TestCase):
    """FR-SCRIPTING-001 acceptance: the PSD gate behaves as the business requires."""

    def setUp(self):
        self.orchestrator = ScriptingContainer().orchestrator

    def test_fr001_accepts_valid_psd_and_exposes_document_facts(self):
        info = self.orchestrator.validate_psd(PsdFilePathVO(value=str(FIXTURE)))
        self.assertEqual((info.width, info.height), (1500, 1500))
        self.assertEqual(info.layer_count, 5)
        self.assertTrue(info.has_layers)

        layers = self.orchestrator.parse_psd(PsdFilePathVO(value=str(FIXTURE)))
        self.assertEqual(
            [layer.display_name for layer in layers],
            [
                "mockup only hoodie",
                "design left",
                "design right",
                "design center",
                "rhinestone",
            ],
        )
        self.assertTrue(all(layer.is_visible for layer in layers))
        self.assertTrue(all(layer.bounds.width > 0 for layer in layers))

    def test_fr001_rejects_missing_file_with_file_not_found(self):
        with self.assertRaisesRegex(FileNotFoundError, "PSD file not found"):
            self.orchestrator.validate_psd(
                PsdFilePathVO(value="/nonexistent/artwork.psd")
            )

    def test_fr001_rejects_unsupported_extension(self):
        with (
            patch("os.path.isfile", return_value=True),
            self.assertRaisesRegex(ValueError, "Only .psd is supported"),
        ):
            self.orchestrator.validate_psd(PsdFilePathVO(value="artwork.psb"))


if __name__ == "__main__":
    unittest.main()
