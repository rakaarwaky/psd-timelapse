# PURPOSE: Port for telemetry and monitoring adapter operations

from abc import ABC, abstractmethod, abstractmethod


class TelemetryAdapterProtocol(ABC):
    """Outbound port for telemetry and monitoring operations."""

    @abstractmethod
    def log_event(self, event_name: str, payload: dict[str, object]) -> None: ...

    @abstractmethod
    def record_metric(self, metric_name: str, value: float) -> None: ...
