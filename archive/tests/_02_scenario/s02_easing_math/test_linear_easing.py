"""
Module: test_linear_easing.py

Tujuan:
    Memvalidasi logika matematika Linear Easing (Input = Output).

Masalah:
    Meskipun sederhana, Linear Easing adalah fallback dasar jika sistem kurva lain gagal, sehingga integritas matematikanya harus dipastikan.

Solusi:
    Memverifikasi bahwa fungsi apply mengembalikan nilai yang identik dengan input (0.0, 0.5, 1.0).
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import EasingCurve, EasingType
from tests._00_foundation.helper_test_output import get_output_dir


class TestLinearEasing(unittest.TestCase):
    """Unit Test: Hanya mengetes LOGIKA MATEMATIKA Linear Easing."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_linear_easing(self) -> None:
        """Test Linear: Input harus sama dengan Output."""
        curve = EasingCurve(name="test", curve_type=EasingType.LINEAR.value)

        self.assertAlmostEqual(curve.apply(0.0), 0.0)
        self.assertAlmostEqual(curve.apply(0.5), 0.5)
        self.assertAlmostEqual(curve.apply(1.0), 1.0)

        msg = "✓ Linear Math OK: output match exactly with input (0.0, 0.5, 1.0)"
        print(msg)

        # Write log output
        self.write_log("test_linear_easing.log", f"TEST PASSED\n{msg}")


if __name__ == "__main__":
    unittest.main()
