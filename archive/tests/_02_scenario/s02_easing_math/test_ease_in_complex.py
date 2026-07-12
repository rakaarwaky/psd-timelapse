"""
Module: test_ease_in_complex.py

Tujuan:
    Memvalidasi logika matematika animasi Ease In (Cubic, Quart, Expo, Sine).

Masalah:
    Memastikan nilai output lebih kecil dari input di awal durasi (t < 1.0) untuk mensimulasikan efek gerakan lambat yang berakselerasi dengan berbagai tingkat keparahan.

Solusi:
    Menggunakan unit test untuk memverifikasi rasio input-output pada titik tengah (t=0.5) dan mencatat hasil eksekusi ke file log.
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import EasingCurve, EasingType
from tests._00_foundation.helper_test_output import get_output_dir


class TestEaseInComplex(unittest.TestCase):
    """Unit Test: Logika Matematika subset Ease In."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_ease_in_complex_types(self) -> None:
        """Test subset Ease In: Input kecil -> Output lebih kecil lagi."""
        types_to_test = [
            EasingType.EASE_IN_CUBIC,
            EasingType.EASE_IN_QUART,
            EasingType.EASE_IN_EXPO,
            EasingType.EASE_IN_SINE,
        ]

        log_messages = []
        for ease_type in types_to_test:
            curve = EasingCurve(name="test", curve_type=ease_type.value)
            result = curve.apply(0.5)

            # Ease In selalu berarti f(0.5) < 0.5
            self.assertLess(result, 0.5)

            # Khusus untuk batas waktu (0.0 dan 1.0)
            self.assertAlmostEqual(curve.apply(0.0), 0.0, places=5)
            self.assertAlmostEqual(curve.apply(1.0), 1.0, places=5)

            msg = f"✓ {ease_type.value} Logic OK: Input 0.5 -> Output {result:.3f}"
            print(msg)
            log_messages.append(msg)

        # Write log output
        final_log = "TEST PASSED\n" + "\n".join(log_messages)
        self.write_log("test_ease_in_complex.log", final_log)


if __name__ == "__main__":
    unittest.main()
