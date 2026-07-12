"""
Module: test_bounce_logic.py

Tujuan:
    Memvalidasi logika matematika animasi Bounce.

Masalah:
    Memastikan efek pantulan berjenjang terjadi dan titik-titik krusial dilewati tanpa error matematika.

Solusi:
    Menggunakan unit test untuk memverifikasi fungsionalitas Bounce Easing (Ease In Bounce & Ease Out Bounce).
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import EasingCurve, EasingType
from tests._00_foundation.helper_test_output import get_output_dir


class TestBounceLogic(unittest.TestCase):
    """Unit Test: Logika Matematika subset Bounce."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_bounce_types(self) -> None:
        """Test Bounce logic: Ease Out Bounce & Ease In Bounce."""
        types_to_test = [
            EasingType.EASE_OUT_BOUNCE,
            EasingType.EASE_IN_BOUNCE,
        ]

        log_messages = []
        for ease_type in types_to_test:
            curve = EasingCurve("test", ease_type.value)

            # Batas waktu harus valid (0.0 dan 1.0)
            self.assertAlmostEqual(curve.apply(0.0), 0.0, places=5)
            self.assertAlmostEqual(curve.apply(1.0), 1.0, places=5)

            # Uji suatu titik di tengah untuk menghindari runtime error
            mid_val = curve.apply(0.5)

            msg = f"✓ {ease_type.value} Logic OK: Bounds (0.0, 1.0) valid, mid value {mid_val:.3f}"
            print(msg)
            log_messages.append(msg)

        # Write log output
        final_log = "TEST PASSED\n" + "\n".join(log_messages)
        self.write_log("test_bounce_logic.log", final_log)


if __name__ == "__main__":
    unittest.main()
