"""
Module: infrastructure_system_time_adapter.py

Tujuan:
    Implementasi TimePort menggunakan jam sistem lokal.

Masalah:
    Logika domain yang memerlukan data waktu (timestamp) harus teruji dan tidak terikat langsung pada time.time().

Solusi:
    infrastructure_system_time_adapter menyediakan akses ke UTC now dan monotonic time melalui interface yang seragam.
"""

import time

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    TimePort,
)


class AdapterSystemTime(TimePort, AdapterMixin):
    """Standard time implementation using Python's time module."""

    def now(self) -> float:
        return time.time()

    def now_ms(self) -> int:
        return int(time.time() * 1000)

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def elapsed_since(self, start: float) -> float:
        return self.now() - start

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="System Time Adapter",
            version="1.0.0",
            library_name="time",
            library_version="Standard Library",
            capabilities=("epoch_time", "sleep", "stopwatch"),
        )

    def health_check(self) -> bool:
        """Time module is always available."""
        return True
