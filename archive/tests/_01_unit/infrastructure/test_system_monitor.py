"""
Module: test_system_monitor.py

Tujuan:
    Memverifikasi fungsionalitas `PsutilSystemMonitor` dalam membaca metrik sistem (RAM, CPU) secara akurat.

Masalah:
    Monitoring sistem yang tidak akurat menyebabkan keputusan throttling atau error reporting yang salah saat render berjalan.

Solusi:
    Menjalankan monitor terhadap proses sistem nyata dan memvalidasi tipe data serta batas nilai (0-100%) untuk CPU dan memori.
"""

from tests._00_foundation.domain_imports import PsutilSystemMonitor


class TestPsutilSystemMonitor:
    """Tests for PsutilSystemMonitor."""

    def test_get_process_memory_rss(self):
        """Test that process RSS memory is returned as positive int."""
        monitor = PsutilSystemMonitor()
        rss = monitor.get_process_memory_rss()
        assert isinstance(rss, int)
        assert rss > 0

    def test_get_virtual_memory_percent(self):
        """Test that virtual memory percentage is in valid range."""
        monitor = PsutilSystemMonitor()
        percent = monitor.get_virtual_memory_percent()
        assert isinstance(percent, float)
        assert 0.0 <= percent <= 100.0

    def test_get_virtual_memory_available(self):
        """Test that available memory is a positive int."""
        monitor = PsutilSystemMonitor()
        available = monitor.get_virtual_memory_available()
        assert isinstance(available, int)
        assert available > 0

    def test_get_cpu_percent(self):
        """Test that CPU percentage is in valid range."""
        monitor = PsutilSystemMonitor()
        cpu = monitor.get_cpu_percent(interval=0.1)
        assert isinstance(cpu, float)
        assert 0.0 <= cpu <= 100.0

    def test_get_cpu_percent_no_interval(self):
        """Test CPU percentage without interval (non-blocking)."""
        monitor = PsutilSystemMonitor()
        cpu = monitor.get_cpu_percent(interval=None)
        assert isinstance(cpu, float)
        assert 0.0 <= cpu <= 100.0
