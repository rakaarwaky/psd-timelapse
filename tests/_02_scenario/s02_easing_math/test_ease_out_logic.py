"""
Module: test_ease_out_logic.py

Tujuan:
    Memvalidasi logika matematika animasi Ease Out (Quad, Cubic, Quart, Expo, Sine).

Masalah:
    Memastikan output berakselerasi melambat di akhir durasi (t=0.5 -> output > 0.5).

Solusi:
    Menggunakan unit test untuk memverifikasi rasio input-output pada titik tengah dan mencatat hasil eksekusi ke file log.
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import EasingCurve, EasingType
from tests._00_foundation.helper_test_output import get_output_dir


class TestEaseOutLogic(unittest.TestCase):
    """Unit Test: Logika Matematika subset Ease Out."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_ease_out_types(self) -> None:
        """Test subset Ease Out: f(0.5) > 0.5 (Cepat di awal, melambat di akhir)."""
        types_to_test = [
            EasingType.EASE_OUT_QUAD,
            EasingType.EASE_OUT_CUBIC,
            EasingType.EASE_OUT_QUART,
            EasingType.EASE_OUT_EXPO,
            EasingType.EASE_OUT_SINE,
        ]

        log_messages = []
        for ease_type in types_to_test:
            curve = EasingCurve(name="test", curve_type=ease_type.value)
            result = curve.apply(0.5)

            # Ease Out selalu berarti f(0.5) > 0.5 (progress lebih cepat di awal)
            self.assertGreater(result, 0.5)

            # Khusus untuk batas waktu (0.0 dan 1.0)
            self.assertAlmostEqual(curve.apply(0.0), 0.0, places=5)
            self.assertAlmostEqual(curve.apply(1.0), 1.0, places=5)

            msg = f"✓ {ease_type.value} Logic OK: Input 0.5 -> Output {result:.3f}"
            print(msg)
            log_messages.append(msg)

        # Write log output
        final_log = "TEST PASSED\n" + "\n".join(log_messages)
        self.write_log("test_ease_out_logic.log", final_log)


if __name__ == "__main__":
    unittest.main()
