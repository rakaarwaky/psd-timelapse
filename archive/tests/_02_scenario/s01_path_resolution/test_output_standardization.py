"""
Module: test_output_standardization.py

Tujuan:
    Memvalidasi kebijakan standarisasi output media dan pembersihan ekstensi file ilegal.

Masalah:
    Akumulasi burst file (PNG/MP4) di root folder dapat menyebabkan kekacauan struktur data, sementara file dengan ekstensi asing dapat mengganggu integritas manifest.

Solusi:
    Menggunakan `BaseScenarioTest` untuk mensimulasikan pembuatan file massal, memverifikasi perpindahan otomatis ke subfolder `png_sequence`, dan memastikan penghapusan file non-standar saat teardown.
"""

import unittest

from tests._00_foundation.base_setup import BaseScenarioTest


class TestOutputStandardization(BaseScenarioTest, unittest.TestCase):
    """Test output file organization and invalid extension cleanup."""

    def setUp(self):
        """Initialize test output."""
        self.setup_output("s01_path_resolution")
        self.output_dir = self._output_path.project_root

    def test_standardization_logic(self):
        """Only json/png/mp4 are kept; png burst moves to png_sequence."""
        print("\n--- Testing Output Standardization ---")
        png_prefix = "std_case_frame_"
        mp4_prefix = "std_case_video_"
        invalid_prefix = "std_case_invalid_"

        # 1. Create 15 PNGs (Should be moved)
        # Minimal 1x1 valid PNG (67 bytes) so they can be previewed
        minimal_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        for i in range(15):
            (self.output_dir / f"{png_prefix}{i:04d}.png").write_bytes(minimal_png)

        # 2. Create 5 MP4s (Should stay at root: below threshold)
        for i in range(5):
            (self.output_dir / f"{mp4_prefix}{i:04d}.mp4").touch()

        # 3. Create invalid formats (Should be removed)
        for i in range(3):
            (self.output_dir / f"{invalid_prefix}{i:04d}.txt").touch()
            (self.output_dir / f"{invalid_prefix}{i:04d}.exr").touch()

        # 4. Trigger Cleanup Manually (to verify in-test)
        # Note: tearDown will call this again, which is safe.
        self.teardown_output()

        # 5. Verify PNGs moved
        png_seq_dir = self.output_dir / "png_sequence"
        self.assertTrue(png_seq_dir.exists(), "png_sequence folder should exist")
        self.assertEqual(
            len(list(png_seq_dir.glob(f"{png_prefix}*.png"))),
            15,
            "All 15 scenario PNGs should be in subfolder",
        )
        self.assertEqual(
            len(list(self.output_dir.glob(f"{png_prefix}*.png"))),
            0,
            "No scenario PNGs should remain at root",
        )

        # 6. Verify MP4s stayed
        mp4_seq_dir = self.output_dir / "mp4_sequence"
        self.assertEqual(
            len(list(self.output_dir.glob(f"{mp4_prefix}*.mp4"))),
            5,
            "All 5 scenario MP4s should remain at root",
        )
        if mp4_seq_dir.exists():
            self.assertEqual(
                len(list(mp4_seq_dir.glob(f"{mp4_prefix}*.mp4"))),
                0,
                "Scenario MP4s should not move when below threshold",
            )

        # 7. Verify invalid formats removed
        self.assertEqual(
            len(list(self.output_dir.glob(f"{invalid_prefix}*.txt"))),
            0,
            "TXT files must be removed by output policy",
        )
        self.assertEqual(
            len(list(self.output_dir.glob(f"{invalid_prefix}*.exr"))),
            0,
            "EXR files must be removed by output policy",
        )

        print("✓ Standardization logic verified")


if __name__ == "__main__":
    unittest.main(verbosity=2)
