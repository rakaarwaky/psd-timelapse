"""
Module: test_load_psd.py

Tujuan:
    Memverifikasi bahwa SmartDirector berhasil mem-load dan mem-parsing file PSD test menjadi layer entities.

Masalah:
    Load PSD adalah gate pertama pipeline; kegagalan silent di sini menyebabkan semua downstream test gagal.

Solusi:
    Menjalankan SmartDirector.load_psd() dengan file test PSD dan memvalidasi bahwa output layer list tidak kosong.
"""

import unittest

from tests._00_foundation.base_setup import load_psd_world


class TestLoadPsd(unittest.TestCase):
    """Test for loading PSD file."""

    def test_load_psd(self):
        """Task 1 Acceptance: Test loads test.psd successfully."""
        print("\n--- Testing PSD Load ---")

        world = load_psd_world()

        self.assertIsNotNone(world, "World should not be None")
        self.assertGreater(world.width, 0, "World width must be positive")
        self.assertGreater(world.height, 0, "World height must be positive")

        layers = list(world.scene.calculate_iterate_all())
        self.assertGreater(len(layers), 0, "PSD should have at least one layer")

        print(f"✓ Loaded PSD: {world.width}x{world.height}, {len(layers)} layers")


if __name__ == "__main__":
    unittest.main(verbosity=2)
