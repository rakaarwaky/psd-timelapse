"""
Module: Adapter_SystemMonitor.py

Tujuan:
    Adapter untuk pemantauan resource sistem menggunakan psutil.

Masalah:
    Layer domain membutuhkan data penggunaan CPU dan Memori tanpa bergantung pada library OS-level tertentu.

Solusi:
    Implementasi PsutilSystemMonitor yang memenuhi kontrak SystemMonitorPort.
"""

from typing import Optional

import psutil


class PsutilSystemMonitor:
    """
    Adapter implementing SystemMonitorPort via psutil.

    Provides CPU, memory, and process-level resource monitoring.
    """

    def __init__(self):
        self._process = psutil.Process()

    def get_process_memory_rss(self) -> int:
        """Get the Resident Set Size (RSS) memory of the current process in bytes."""
        return self._process.memory_info().rss

    def get_virtual_memory_percent(self) -> float:
        """Get the current system-wide virtual memory usage percentage (0.0 - 100.0)."""
        return psutil.virtual_memory().percent

    def get_virtual_memory_available(self) -> int:
        """Get the amount of available virtual memory in bytes."""
        return psutil.virtual_memory().available

    def get_cpu_percent(self, interval: Optional[float] = None) -> float:
        """Get the current system-wide CPU usage percentage (0.0 - 100.0)."""
        return psutil.cpu_percent(interval=interval)

    def get_cpu_count(self) -> int:
        """Get the number of logical CPUs in the system."""
        return psutil.cpu_count() or 1

    def get_virtual_memory_total(self) -> int:
        """Get the total amount of virtual memory in bytes."""
        return psutil.virtual_memory().total

    def get_disk_usage(self, path: str) -> dict:
        """Get disk usage for the given path. Returns dict with free, total, used, percent."""
        usage = psutil.disk_usage(path)
        return {
            "free": usage.free,
            "total": usage.total,
            "used": usage.used,
            "percent": usage.percent,
        }
