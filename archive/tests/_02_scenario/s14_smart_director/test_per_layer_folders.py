"""
Module: test_per_layer_folders.py

Tujuan:
    Memverifikasi bahwa SmartDirector membuat per-layer output folder structure yang benar.

Masalah:
    Folder structure yang salah menyebabkan rendering engine tidak dapat menemukan output frame per layer.

Solusi:
    Menjalankan SmartDirector dan memvalidasi bahwa direktori untuk setiap layer ada dan berisi frame yang benar.
"""

import unittest

from tests._00_foundation.base_setup import BaseScenarioTest, load_psd_world
from tests._00_foundation.domain_imports import (
    SequencingStrategy,
    create_timeline,
)


class TestPerLayerFolders(BaseScenarioTest):
    """Test for per-layer folder creation."""

    def setUp(self):
        """Initialize test paths in standard scenario root."""
        self.setup_output("s14_smart_director")
        self.output_dir = self._output_path.project_root
        self.layer_static_dir = self.output_dir / "per_layer_static_case"
        self.layer_animated_dir = self.output_dir / "per_layer_anim_case"

        for layer_dir in (self.layer_static_dir, self.layer_animated_dir):
            if layer_dir.exists():
                for nested in layer_dir.rglob("*"):
                    if nested.is_file():
                        nested.unlink()
                for nested_dir in sorted(
                    [d for d in layer_dir.rglob("*") if d.is_dir()],
                    reverse=True,
                ):
                    nested_dir.rmdir()
                layer_dir.rmdir()
            layer_dir.mkdir(parents=True, exist_ok=True)

    def test_per_layer_folders(self):
        """Task 1 Acceptance: Per-layer folders created."""
        print("\n--- Testing Per-Layer Output Folders ---")

        world = load_psd_world()
        layers = list(world.scene.calculate_iterate_all())
        create_timeline(layers, strategy=SequencingStrategy.STAGGERED)

        # 1. Create Dummy Layers
        # Layer A: Static (1 frame) -> Should remain FLAT
        (self.layer_static_dir / "frame_00000.png").touch()

        # Layer B: Animated (15 frames) -> Should move to png_sequence
        for i in range(15):
            (self.layer_animated_dir / f"frame_{i:04d}.png").touch()

        # 2. Trigger Cleanup (Simulate End of Render) on scenario root
        self._output_service.organize_output_files(self._output_path)

        # 3. Verify Layer A (Static) - FLAT
        self.assertTrue(
            (self.layer_static_dir / "frame_00000.png").exists(),
            "Static file should remain in root",
        )
        self.assertFalse(
            (self.layer_static_dir / "png_sequence").exists(),
            "Static layer should NOT have png_sequence",
        )

        # 4. Verify Layer B (Animated) - SEQUENCED
        self.assertTrue(
            (self.layer_animated_dir / "png_sequence").exists(),
            "Animated layer SHOULD have png_sequence",
        )
        self.assertEqual(
            len(list((self.layer_animated_dir / "png_sequence").glob("*.png"))),
            15,
        )

        print(
            "✓ Layer Structure Verified: Static layers are flat, Animated layers are sequenced."
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
