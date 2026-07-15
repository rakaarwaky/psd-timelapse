"""
Purpose: Menetapkan tanggung jawab modul `_07_dtos/_03_telemetry/batch` sebagai bagian taxonomy pada area `_07_dtos/_03_telemetry`.
"""

from dataclasses import dataclass
from typing import Any, Dict

# UNRESOLVED: TelemetryBatchDTO
# UNRESOLVED: TaxonomyTelemetryBatchDTO
# UNRESOLVED: TelemetryMetric


@dataclass
class TelemetryBatchDTO(TaxonomyTelemetryBatchDTO):
    """
    Capability-level implementation of TelemetryBatchDTO.
    (Can add runtime-only logic here if needed)
    """

    def __post_init__(self):
        """Initialize default values."""
        # Call parent's __post_init__ if it exists and is needed
        super().__post_init__()
        if self.custom_metrics is None:
            self.custom_metrics = []
        if self.spans is None:
            self.spans = []

    def calculate_add_metric(self, metric: TelemetryMetric) -> None:
        """Add a metric to the batch."""
        if self.custom_metrics is None:
            self.custom_metrics = []
        self.custom_metrics.append(metric)

    def calculate_add_span(self, span: Dict[str, Any]) -> None:
        """Add a tracing span to the batch."""
        if self.spans is None:
            self.spans = []
        self.spans.append(span)


# ---- from capabilities_observability.py ----


# ---- from capabilities_correlation.py ----


import contextvars
from typing import Optional

# ContextVar untuk menyimpan correlation ID dalam konteks async
_correlation_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "correlation_id", default=None
)


def set_correlation_id(correlation_id: str) -> None:
    """
    Set correlation ID for current context.

    Args:
        correlation_id: Unique identifier for request/trace
    """
    _correlation_id.set(correlation_id)


def get_correlation_id() -> Optional[str]:
    """
    Get correlation ID from current context.

    Returns:
        Correlation ID if set, None otherwise
    """
    return _correlation_id.get()


# ---- from capabilities_telemetry_batch_collector.py ----


from datetime import datetime, timezone
from uuid import uuid4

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
