"""Port contract for the in-process job queue."""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ConfigDataVO, CountVO, MessageVO, ToggleVO


class JobExecutionPort(ABC):
    """Port satisfied by the queue capability."""

    @abstractmethod
    def emit(self, event_name: MessageVO, payload: object) -> ToggleVO:
        """Enqueue a notification payload."""
        ...

    @abstractmethod
    def subscribe(self, event_name: MessageVO, callback: object) -> ToggleVO:
        """Register a queue notification callback."""
        ...

    @abstractmethod
    def get_stats(self) -> ConfigDataVO:
        """Return queue statistics."""
        ...

    @abstractmethod
    def get_pending_count(self) -> CountVO:
        """Return the number of pending messages."""
        ...

    @abstractmethod
    def get_processing_count(self) -> CountVO:
        """Return the number of messages currently processing."""
        ...


__all__ = ["JobExecutionPort"]
