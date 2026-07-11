# PURPOSE: Port for telemetry and monitoring adapter operations

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO
from ..common.taxonomy_base_event import EventPayload


class TelemetryAdapterProtocol(ABC):
    """Outbound port for telemetry and monitoring operations."""

    @abstractmethod
    def log_event(self, event_name: ScalarVO, payload: EventPayload) -> None: ...

    @abstractmethod
    def record_metric(self, metric_name: ScalarVO, value: ScalarVO) -> None: ...
