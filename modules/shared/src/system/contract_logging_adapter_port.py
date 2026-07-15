# PURPOSE: Logging / monitoring / time adapter port (system logging concern)

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import (
    MessageVO,
    ToggleVO,
    ScalarVO,
    Duration,
)


class LoggingAdapterPort(ABC):
    """Port satisfied by the structured logging + monitoring + time adapters."""

    # --- logger ---
    @abstractmethod
    def info(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def warning(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def error(self, msg: MessageVO) -> ToggleVO: ...

    @abstractmethod
    def debug(self, msg: MessageVO) -> ToggleVO: ...

    # --- system monitor ---
    @abstractmethod
    def get_cpu_percent(self) -> ScalarVO: ...

    @abstractmethod
    def get_memory_usage(self) -> ScalarVO: ...

    @abstractmethod
    def get_gpu_usage(self) -> ScalarVO: ...

    # --- time ---
    @abstractmethod
    def now(self) -> ScalarVO: ...

    @abstractmethod
    def now_ms(self) -> ScalarVO: ...

    @abstractmethod
    def sleep(self, seconds: Duration) -> ToggleVO: ...

    @abstractmethod
    def elapsed_since(self, marker) -> Duration: ...

    @abstractmethod
    def health_check(self) -> ToggleVO: ...


__all__ = ["LoggingAdapterPort"]
