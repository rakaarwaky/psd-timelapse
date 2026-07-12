"""
Module: test_empty_timeline.py

Tujuan:
    Memverifikasi bahwa `ScriptingDirector` menangani kasus PSD tanpa layer dengan benar — mengembalikan `AnimationPlan` kosong atau mengangkat error yang tepat.

Masalah:
    Timeline yang dibangun dari PSD kosong dapat menyebabkan division-by-zero atau IndexError di downstream rendering stage.

Solusi:
    Menggunakan mock PSD port yang mengembalikan list layer kosong dan memvalidasi response director adalah aman (tidak crash dan hasilnya terdefinisi).
"""

import unittest

from tests._00_foundation.domain_imports import plan_smart_timeline


class TestEmptyTimeline(unittest.TestCase):
    """Test: Planning tanpa layer harus return timeline kosong."""

    def test_empty_timeline(self) -> None:
        """Test: Planning tanpa layer harus return timeline kosong."""
        timeline = plan_smart_timeline([], lambda l, w, h: None, 1000, 1000)
        self.assertEqual(len(timeline.actions), 0)
        self.assertEqual(timeline.duration_seconds, 0.0)


if __name__ == "__main__":
    unittest.main()
