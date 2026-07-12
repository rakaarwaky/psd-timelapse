"""
Module: test_overshoot_logic.py

Tujuan:
    Memvalidasi logika matematika animasi "Back Easing" atau overshoot (efek mantul).

Masalah:
    Memastikan kurva overshoot tetap mencapai presisi target di akhir animasi (t=1.0) meskipun nilainya sempat melewati batas selama durasi berlangsung.

Solusi:
    Menggunakan unit test untuk memverifikasi output `EasingCurve` dengan tipe `EASE_OUT_BACK` pada parameter kritis.
"""

import unittest
from pathlib import Path

from tests._00_foundation.domain_imports import EasingCurve, EasingType
from tests._00_foundation.helper_test_output import get_output_dir

"""Test Overshoot Logic: Animasi mantul sedikit."""

# Overshoot constant for back easing
OVERSHOOT_FACTOR = 1.70158


class TestOvershootLogic(unittest.TestCase):
    """Unit Test: Hanya mengetes LOGIKA MATEMATIKA Overshoot."""

    def setUp(self) -> None:
        self.output_dir: Path = get_output_dir(self)

    def write_log(self, filename: str, content: str) -> None:
        """Writes log file to standard scenario output directory."""
        log_path = self.output_dir / filename
        log_path.write_text(content, encoding="utf-8")
        print(f"[Log] Written to: {log_path}")

    def test_overshoot_logic(self) -> None:
        """Test Logic 'Overshoot' (mantul sedikit)."""
        # Bayangkan animasi yang kebablasan sedikit lalu balik lagi
        curve = EasingCurve(
            name="test",
            curve_type=EasingType.EASE_OUT_BACK.value,
            parameters={"overshoot": OVERSHOOT_FACTOR},
        )

        # Di t=1.0 seharusnya tetap 1.0 (posisi akhir pas)
        self.assertAlmostEqual(curve.apply(1.0), 1.0)

        # Tapi di tengah jalan mungkin > 1.0
        # (ini susah dicek visual, gampang dicek angka)
        peak_val = curve.apply(0.7)
        self.assertGreater(peak_val, 1.0)

        msg = f"✓ Overshoot Logic OK: Ends exactly at 1.0, but peaks above 1.0 mid-animation (e.g. {peak_val:.3f} at t=0.7)"
        print(msg)

        # Write log output
        self.write_log("test_overshoot_logic.log", f"TEST PASSED\n{msg}")


if __name__ == "__main__":
    unittest.main()
