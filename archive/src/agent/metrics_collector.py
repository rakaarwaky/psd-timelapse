"""
Module: metrics_collector.py

Tujuan:
    Pengumpulan metrik performa dan operasional sistem.

Masalah:
    Dibutuhkan visibilitas terhadap durasi render, penggunaan memori, dan jumlah job yang sukses/gagal secara real-time.

Solusi:
    Menediakan decorator dan fungsi pencatatan metrik yang terintegrasi dengan sistem monitoring eksternal.
"""

import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict

import psutil


@dataclass
class SystemMetrics:
    cpu_percent: float = 0.0
    memory_used_mb: float = 0.0
    active_threads: int = 0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class MetricsCollector:
    """
    Collects and aggregates application performance metrics.
    Supports real-time system monitoring and custom event tracking.
    """

    def __init__(self):
        self._metrics: Dict[str, Any] = {
            "renders_completed": 0,
            "renders_failed": 0,
            "total_render_time": 0.0,
            "api_requests_total": 0,
        }
        self._lock = threading.Lock()
        self._start_time = time.time()

    def get_system_stats(self) -> SystemMetrics:
        """Returns current OS-level resource usage."""
        process = psutil.Process()
        return SystemMetrics(
            cpu_percent=psutil.cpu_percent(),
            memory_used_mb=process.memory_info().rss / (1024 * 1024),
            active_threads=threading.active_count(),
        )

    def increment_render(self, duration: float, success: bool = True):
        with self._lock:
            if success:
                self._metrics["renders_completed"] += 1
                self._metrics["total_render_time"] += duration
            else:
                self._metrics["renders_failed"] += 1

    def track_api_request(self):
        with self._lock:
            self._metrics["api_requests_total"] += 1

    def get_report(self) -> Dict[str, Any]:
        """Generates a full telemetry report."""
        sys_stats = self.get_system_stats()
        uptime = time.time() - self._start_time

        with self._lock:
            report = {
                "uptime_seconds": round(uptime, 2),
                "system": {
                    "cpu_usage_percent": sys_stats.cpu_percent,
                    "memory_mb": round(sys_stats.memory_used_mb, 2),
                    "threads": sys_stats.active_threads,
                },
                "application": self._metrics.copy(),
            }

            # Calculate averages
            if report["application"]["renders_completed"] > 0:
                avg = (
                    report["application"]["total_render_time"]
                    / report["application"]["renders_completed"]
                )
                report["application"]["avg_render_time"] = round(avg, 3)

            return report


# Singleton Telemetry Collector
metrics_collector = MetricsCollector()
