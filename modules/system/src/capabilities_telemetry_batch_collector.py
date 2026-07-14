"""
Module: collect_telemetry_batch.py

Tujuan:
    Menstandarkan pengumpulan metrik telemetri sistem.

Masalah:
    Telemetri masih dikumpulkan secara ad-hoc tanpa
    tipe domain batch dari taxonomy.

Solusi:
    TelemetryBatchCollector memakai TelemetryBatchDTO dan
    TelemetryMetric taxonomy untuk menghasilkan batch
    telemetri yang konsisten dan siap dikirim.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from modules.system.src.infrastructure_telemetry_batch import TelemetryBatchDTO
from src.core._02_capabilities._05_system.system_protocol import MetricType, SystemMetrics, TelemetryMetric  # UNRESOLVED


def create_telemetry_batch(job_id: str | None = None) -> TelemetryBatchDTO:
    """Buat batch telemetri kosong."""
    return TelemetryBatchDTO(
        batch_id=str(uuid4()),
        timestamp=datetime.now(timezone.utc),
        job_id=job_id,
    )


def add_gauge_metric(
    batch: TelemetryBatchDTO,
    name: str,
    value: float,
    unit: str = "",
) -> None:
    """Tambahkan metrik gauge ke batch."""
    metric = TelemetryMetric(
        name=name,
        value=value,
        metric_type=MetricType.GAUGE,
        unit=unit,
        timestamp=datetime.now(timezone.utc),
    )
    batch.add_metric(metric)


def add_timer_metric(
    batch: TelemetryBatchDTO,
    name: str,
    duration_ms: float,
) -> None:
    """Tambahkan metrik timer ke batch."""
    metric = TelemetryMetric(
        name=name,
        value=duration_ms,
        metric_type=MetricType.TIMER,
        unit="ms",
        timestamp=datetime.now(timezone.utc),
    )
    batch.add_metric(metric)


def attach_system_metrics(
    batch: TelemetryBatchDTO,
    cpu_percent: float,
    memory_percent: float,
    gpu_memory_percent: float | None = None,
) -> None:
    """Lampirkan metrik sistem ke batch."""
    batch.system_metrics = SystemMetrics(
        cpu_percent=cpu_percent,
        memory_percent=memory_percent,
        gpu_memory_percent=gpu_memory_percent,
    )


__all__ = [
    "create_telemetry_batch",
    "add_gauge_metric",
    "add_timer_metric",
    "attach_system_metrics",
]
