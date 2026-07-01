"""
Module: Adapter_Time_System.py

Tujuan:
    Adapter untuk operasi terkait waktu sistem.

Masalah:
    Penggunaan time.time() langsung di domain menyulitkan unit testing karena waktu sulit di-mock.

Solusi:
    Membungkus fungsi waktu standar dalam SystemTimeAdapter yang mengikuti TimePort.
"""

import time

from src.infrastructure._01_platform.protocol import TimePort


class SystemTimeAdapter:
    """
    Adapter implementing TimePort via Python's standard time module.
    """

    def now(self) -> float:
        """Get current time as Unix timestamp (seconds)."""
        return time.time()

    def now_ms(self) -> int:
        """Get current time in milliseconds."""
        return int(time.time() * 1000)

    def sleep(self, seconds: float) -> None:
        """Sleep for specified duration."""
        time.sleep(seconds)

    def elapsed_since(self, start: float) -> float:
        """Calculate elapsed time since start timestamp."""
        return time.time() - start
