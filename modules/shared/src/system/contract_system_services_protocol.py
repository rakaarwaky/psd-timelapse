"""Protocols for system services composed by the system root container."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import ContextManager, Optional

from apscheduler.triggers.cron import CronTrigger
from ..common.taxonomy_common_vo import ConfigDataVO, ToggleVO
from .contract_job_execution_protocol import JobExecutionPort
from .taxonomy_job_execution_vo import QueueMessageVO


class QueuePort(JobExecutionPort, ABC):
    """Queue operations consumed by workers and system agents."""

    name: str

    @abstractmethod
    async def enqueue(self, data: object, **kwargs: object) -> str:
        """Enqueue one payload and return its runtime identifier."""
        ...

    @abstractmethod
    async def dequeue(self) -> QueueMessageVO | None:
        """Return the next pending message, if one exists."""
        ...

    @abstractmethod
    async def acknowledge(self, message_id: str) -> bool:
        """Mark a processing message as completed."""
        ...

    @abstractmethod
    async def fail(self, message_id: str, error: str, retry: bool = True) -> bool:
        """Mark a processing message as failed or retryable."""
        ...


class DistributedLockPort(ABC):
    """Port for one distributed lock lease."""

    @abstractmethod
    def acquire(self) -> bool:
        """Acquire the lock lease."""
        ...

    @abstractmethod
    def release(self) -> bool:
        """Release the lock lease when owned by this instance."""
        ...

    @abstractmethod
    def lock(self) -> ContextManager[None]:
        """Expose the lock lease as a context manager."""
        ...


class LockManagerPort(ABC):
    """Port for creating distributed lock leases."""

    @abstractmethod
    def lock(
        self,
        lock_name: str,
        timeout: int = 30,
        retry_interval: float = 0.1,
        max_retries: int = 30,
    ) -> ContextManager[None]:
        """Create a context-managed lock lease."""
        ...


class QueueWorkerPort(ABC):
    """Lifecycle port for a background queue worker."""

    @abstractmethod
    async def start(self) -> None:
        """Start worker tasks."""
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Stop worker tasks gracefully."""
        ...

    @abstractmethod
    def get_stats(self) -> ConfigDataVO:
        """Return worker counters as configuration data."""
        ...

    @property
    @abstractmethod
    def is_running(self) -> ToggleVO:
        """Return the worker lifecycle state."""
        ...


class SchedulerServicePort(ABC):
    """Lifecycle port for the scheduled-job service."""

    @abstractmethod
    def initialize(self) -> None:
        """Initialize external scheduler dependencies."""
        ...

    @abstractmethod
    def start(self) -> None:
        """Start scheduled jobs."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Stop scheduled jobs and release dependencies."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Close external scheduler dependencies."""
        ...

    @abstractmethod
    def add_job(
        self,
        job_id: str,
        func: Callable,
        trigger: CronTrigger,
        name: Optional[str] = None,
        args: Optional[list] = None,
        kwargs: Optional[dict] = None,
    ) -> None:
        """Register one scheduled job."""
        ...
