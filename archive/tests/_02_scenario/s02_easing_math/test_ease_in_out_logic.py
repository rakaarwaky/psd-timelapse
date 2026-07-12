"""
Module: test_ease_in_out_logic.py

Tujuan:
    Memvalidasi logika matematika animasi Ease In Out.

Masalah:
    Memastikan kurva bersifat simetris (lambat di awal, cepat di tengah, lambat di akhir).

Solusi:
    Menggunakan unit test untuk memverifikasi bahwa titik tengah f(0.5) persis berada di 0.5, sedangkan pergerakan sebelum dan sesudah titik tengah mengikuti logika simetris.
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import EasingCurve, EasingType
from tests._00_foundation.helper_test_output import get_output_dir


class TestEaseInOutLogic(unittest.TestCase):
    """Unit Test: Logika Matematika subset Ease In Out."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_ease_in_out_types(self) -> None:
        """Test subset Ease In Out: Simetri di 0.5."""
        types_to_test = [
            EasingType.EASE_IN_OUT_QUAD,
            EasingType.EASE_IN_OUT_CUBIC,
            EasingType.EASE_IN_OUT_QUART,
            EasingType.EASE_IN_OUT_EXPO,
            EasingType.EASE_IN_OUT_SINE,
        ]

        log_messages = []
        for ease_type in types_to_test:
            curve = EasingCurve(name="test", curve_type=ease_type.value)

            # Pada t=0.5, fungsi simetris ease-in-out seharusnya menghasilkan tepat 0.5
            mid_result = curve.apply(0.5)
            self.assertAlmostEqual(mid_result, 0.5, places=5)

            # Pada titik 0.25 (kuarter pertama, harus < 0.25 karena ease in)
            q1_result = curve.apply(0.25)
            self.assertLess(q1_result, 0.25)

            # Pada titik 0.75 (kuarter ketiga, harus > 0.75 karena ease out)
            q3_result = curve.apply(0.75)
            self.assertGreater(q3_result, 0.75)

            # Khusus untuk batas waktu (0.0 dan 1.0)
            self.assertAlmostEqual(curve.apply(0.0), 0.0, places=5)
            self.assertAlmostEqual(curve.apply(1.0), 1.0, places=5)

            msg = f"✓ {ease_type.value} Logic OK: Symmetric (t=0.25=>{q1_result:.3f}, t=0.5=>{mid_result:.3f}, t=0.75=>{q3_result:.3f})"
            print(msg)
            log_messages.append(msg)

        # Write log output
        final_log = "TEST PASSED\n" + "\n".join(log_messages)
        self.write_log("test_ease_in_out_logic.log", final_log)


if __name__ == "__main__":
    unittest.main()
