# PURPOSE: Unified logging, time, and notification adapter port

from abc import ABC, abstractmethod

from ..common.taxonomy_event_constant import RENDERINGEVENTNAME_OUTPUT_GENERATED
from ..common.taxonomy_common_vo import (
    MessageVO,
    ToggleVO,
    ScalarVO,
    Duration,
    EventNameVO,
    MarkerVO,
    CallbackVO,
)
from ..common.taxonomy_base_event import EventPayload


class LoggingMonitorPort(ABC):
    """Unified port for logging, time operations, and notifications."""

    default_output_event: str = RENDERINGEVENTNAME_OUTPUT_GENERATED

    @abstractmethod
    def info(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def warning(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def error(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def debug(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def now(self) -> ScalarVO: ...

    @abstractmethod
    def now_ms(self) -> ScalarVO: ...

    @abstractmethod
    def sleep(self, seconds: Duration) -> ToggleVO: ...

    @abstractmethod
    def elapsed_since(self, marker: MarkerVO) -> Duration: ...

    @abstractmethod
    def health_check(self) -> ToggleVO: ...

    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO: ...

    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO: ...


# Compatibility names retained for modules that use the older split-port API.
LoggingAdapterPort = LoggingMonitorPort
TimePort = LoggingMonitorPort

__all__ = ["LoggingMonitorPort", "LoggingAdapterPort", "TimePort"]
