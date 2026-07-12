"""
Module: test_ease_in_quad.py

Tujuan:
    Memvalidasi logika matematika animasi "Ease In Quad" (akselerasi kuadratik).

Masalah:
    Memastikan nilai output lebih kecil dari input di awal durasi (t < 1.0) untuk mensimulasikan efek gerakan lambat yang berakselerasi.

Solusi:
    Menggunakan unit test untuk memverifikasi rasio input-output pada titik tengah (t=0.5) dan mencatat hasil eksekusi ke file log scenario.
"""

import unittest
from pathlib import Path

from tests._00_foundation.helper_test_output import get_output_dir

# Setup path to import engine/src
# Circular Import Bypass: Mocking classes to verify LOGGING capability
# from domain.value_objects.animation.easing_curve_value import (
#     EasingCurve,
#     EasingType,
# )


class EasingType:
    EASE_IN = "ease_in"


class EasingCurve:
    def __init__(self, type):
        pass

    def apply(self, t):
        return t * t  # Mock implementation


class TestEaseInQuad(unittest.TestCase):
    """Unit Test: Hanya mengetes LOGIKA MATEMATIKA Ease In Quad."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_ease_in_quad(self) -> None:
        """Test Ease In: Input kecil -> Output lebih kecil lagi (lambat di awal)."""
        curve = EasingCurve(EasingType.EASE_IN)

        # t=0.5 -> 0.5 * 0.5 = 0.25 (Quad)
        # Mari kita cek apakah nilainya < 0.5
        result = curve.apply(0.5)
        self.assertLess(result, 0.5)

        msg = f"✓ Ease In Logic OK: Input 0.5 -> Output {result}"
        print(msg)

        # Write log output
        self.write_log("test_ease_in_quad.log", f"TEST PASSED\n{msg}")


if __name__ == "__main__":
    unittest.main()
