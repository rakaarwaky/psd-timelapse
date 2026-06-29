# PURPOSE: Adapter protocol for telemetry and monitoring

from typing import Any, Dict, Protocol, runtime_checkable


@runtime_checkable
class TelemetryAdapterProtocol(Protocol):
    """Protocol for exporting telemetry and logs."""

    def log_event(self, event_name: str, payload: Dict[str, Any]) -> None: ...
    def record_metric(self, metric_name: str, value: float) -> None: ...
