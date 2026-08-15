# PURPOSE: Job execution adapter port (system job management concern)

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import (
    ToggleVO,
    CountVO,
    EventNameVO,
    CallbackVO,
    ConfigDataVO,
)
from ..common.taxonomy_base_event import EventPayload


class JobExecutionPort(ABC):
    """Port satisfied by the job queue adapter.

    Worker / scheduler / lock adapters live in the same module but are
    separate classes; this port defines the queue surface they share.
    """

    # --- notification (queue emits events) ---
    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO: ...

    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO: ...

    # --- queue ---
    @abstractmethod
    def get_stats(self) -> ConfigDataVO: ...

    @abstractmethod
    def get_pending_count(self) -> CountVO: ...

    @abstractmethod
    def get_processing_count(self) -> CountVO: ...


__all__ = ["JobExecutionPort"]
