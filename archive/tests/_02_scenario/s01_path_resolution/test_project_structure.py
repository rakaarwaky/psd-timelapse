"""
Module: test_project_structure.py

Tujuan:
    Memastikan konsistensi struktur direktori proyek yang dihasilkan oleh `MediaOutputPath`.

Masalah:
    Divergensi struktur folder (layout, ui, final) dapat mematahkan pipeline rendering dan skema output media.

Solusi:
    Menggunakan unit test untuk memverifikasi akurasi konstruksi path absolut dan relatif pada objek `MediaOutputPath`.
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import MediaOutputPath


class TestProjectStructure(unittest.TestCase):
    """Unit Test: MediaOutputPath project structure consistency."""

    def test_project_structure(self) -> None:
        """Test: Struktur folder standar (layout, ui, final)."""
        base = Path("/tmp/engine_media")
        project_id = "unit_test_proj"

        media_path = MediaOutputPath(base_path=base, project_id=project_id)

        # Cek path construction
        self.assertEqual(media_path.project_root, base / project_id)
        self.assertEqual(media_path.final_frames_dir, base / project_id)
        self.assertEqual(media_path.layout_dir, base / project_id / "layout")

        # Cek manifest path
        self.assertTrue(str(media_path.manifest_path).endswith("_manifest.json"))


if __name__ == "__main__":
    unittest.main()
