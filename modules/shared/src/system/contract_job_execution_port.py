# PURPOSE: Job execution adapter port (system job management concern)

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import (
    ToggleVO,
    CountVO,
    EventNameVO,
    EventPayload,
    CallbackVO,
    Duration,
)


class JobExecutionPort(ABC):
    """Port satisfied by the job queue / worker / scheduler / lock adapters."""

    # --- notification (queue emits events) ---
    @abstractmethod
    def emit(self, event_name: EventNameVO, payload: EventPayload) -> ToggleVO: ...

    @abstractmethod
    def subscribe(self, event_name: EventNameVO, callback: CallbackVO) -> ToggleVO: ...

    # --- queue ---
    @abstractmethod
    def enqueue(self, message) -> ToggleVO: ...

    @abstractmethod
    def dequeue(self, topic: str): ...

    @abstractmethod
    def get_stats(self) -> dict: ...

    @abstractmethod
    def get_pending_count(self) -> CountVO: ...

    @abstractmethod
    def get_processing_count(self) -> CountVO: ...

    # --- worker / scheduler / lock ---
    @abstractmethod
    def register_worker(self, worker) -> ToggleVO: ...

    @abstractmethod
    def schedule(self, job, cron: str) -> ToggleVO: ...

    @abstractmethod
    def acquire_lock(self, name: str, ttl: Duration) -> ToggleVO: ...

    @abstractmethod
    def release_lock(self, name: str) -> ToggleVO: ...


__all__ = ["JobExecutionPort"]
