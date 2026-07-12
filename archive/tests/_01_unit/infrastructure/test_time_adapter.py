"""
Module: test_time_adapter.py

Tujuan:
    Memverifikasi fungsionalitas `SystemTimeAdapter`: akurasi timestamp, unit milidetik, dan kalkulasi elapsed time.

Masalah:
    Kesalahan unit waktu (detik vs millisecond) atau drift pada `elapsed_since` berdampak ke sinkronisasi frame dan perhitungan progress render.

Solusi:
    Menjalankan adapter terhadap waktu sistem nyata dan memverifikasi bahwa hasil `now()`, `now_ms()`, dan `elapsed_since()` berada dalam rentang yang masuk akal.
"""

import time

from tests._00_foundation.domain_imports import SystemTimeAdapter


class TestSystemTimeAdapter:
    """Tests for SystemTimeAdapter."""

    def test_now_returns_float(self):
        """Test that now() returns a float timestamp."""
        adapter = SystemTimeAdapter()
        result = adapter.now()
        assert isinstance(result, float)
        assert result > 0

    def test_now_is_current(self):
        """Test that now() returns approximately the current time."""
        adapter = SystemTimeAdapter()
        before = time.time()
        result = adapter.now()
        after = time.time()
        assert before <= result <= after

    def test_now_ms_returns_int(self):
        """Test that now_ms() returns an integer."""
        adapter = SystemTimeAdapter()
        result = adapter.now_ms()
        assert isinstance(result, int)
        assert result > 0

    def test_now_ms_is_milliseconds(self):
        """Test that now_ms() is in milliseconds (roughly 1000x now())."""
        adapter = SystemTimeAdapter()
        seconds = adapter.now()
        milliseconds = adapter.now_ms()
        # Should be within 1 second difference
        assert abs(milliseconds - int(seconds * 1000)) < 1000

    def test_elapsed_since(self):
        """Test elapsed_since calculates time difference."""
        adapter = SystemTimeAdapter()
        start = adapter.now()
        # Small busy-wait
        _ = sum(range(10000))
        elapsed = adapter.elapsed_since(start)
        assert elapsed >= 0
        assert elapsed < 1.0  # Should be very fast
