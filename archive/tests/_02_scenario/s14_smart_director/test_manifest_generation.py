"""
Module: test_manifest_generation.py

Tujuan:
    Memverifikasi bahwa SmartDirector menghasilkan manifest file yang valid setelah processing PSD.

Masalah:
    Manifest yang tidak valid menyebabkan frontend tidak dapat menampilkan preview layer.

Solusi:
    Menjalankan SmartDirector dan memvalidasi bahwa manifest JSON file ada dan berisi metadata semua layer.
"""

import unittest
from pathlib import Path

from tests._00_foundation.base_setup import BaseScenarioTest, load_psd_world
from tests._00_foundation.domain_imports import (
    SequencingStrategy,
    create_timeline,
    generate_manifest,
    save_manifest,
)


class TestManifestGeneration(BaseScenarioTest):
    """Test for manifest generation."""

    def setUp(self):
        """Initialize output in the standard smart_director scenario root."""
        self.setup_output("s14_smart_director")
        self.output_dir = self._output_path.project_root
        self.manifest_path = self.output_dir / "manifest_generation_case.json"
        if self.manifest_path.exists():
            self.manifest_path.unlink()

    def test_manifest_generation(self):
        """Task 1 Acceptance: manifest.json created with correct structure."""
        print("\n--- Testing Manifest Generation ---")

        world = load_psd_world()
        layers = list(world.scene.calculate_iterate_all())
        timeline = create_timeline(layers, strategy=SequencingStrategy.STAGGERED)

        try:
            manifest = generate_manifest(timeline, fps=24)
            save_manifest(manifest, Path(self.manifest_path))

            self.assertIsNotNone(manifest.total_frames)
            self.assertIsNotNone(manifest.fps)
            self.assertIsNotNone(manifest.layers)
            self.assertIsInstance(manifest.layers, list)
            self.assertTrue(
                self.manifest_path.exists(), "Manifest file should be written"
            )

            print(f"✓ Manifest generated: {self.manifest_path}")

        except ImportError:
            self.fail("Could not import manifest generation functions via orchestrator")


if __name__ == "__main__":
    unittest.main(verbosity=2)
