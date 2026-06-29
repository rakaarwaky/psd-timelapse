"""
Module: batch.py

Tujuan:
    Menetapkan tanggung jawab modul `_07_dtos/_03_telemetry/batch` sebagai bagian taxonomy pada area `_07_dtos/_03_telemetry`.

Masalah:
    Tanpa batas eksplisit, definisi di `_07_dtos/_03_telemetry/batch` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_07_dtos/_03_telemetry`.

Solusi:
    Mendefinisikan `MetricType, TelemetryMetric, SystemMetrics` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_07_dtos/_03_telemetry/batch.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from dataclasses import dataclass
from typing import Any, Dict

from src.core._01_taxonomy._07_dtos._03_telemetry.batch import (
    TelemetryBatchDTO as TaxonomyTelemetryBatchDTO,
)
from src.core._01_taxonomy._07_dtos._03_telemetry.batch import (
    TelemetryMetric,
)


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
