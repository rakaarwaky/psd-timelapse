"""Merged concern module: infrastructure_logging. Consolidates: infrastructure_structured_logger, infrastructure_adapters."""

from __future__ import annotations


# ---- from infrastructure_structured_logger.py ----


import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

try:
    from pythonjsonlogger import jsonlogger
except ModuleNotFoundError:  # pragma: no cover - optional dependency fallback
    jsonlogger = None


class LogLevel(str, Enum):
    """Standard log levels."""

    ERROR = "ERROR"
    WARN = "WARN"
    INFO = "INFO"
    DEBUG = "DEBUG"


class LogEvent(str, Enum):
    """Generic log events that can be used across domains."""

    # Domain-agnostic events
    EVENT_START = "EVENT_START"
    EVENT_COMPLETE = "EVENT_COMPLETE"
    EVENT_FAILED = "EVENT_FAILED"
    VALIDATION_PASSED = "VALIDATION_PASSED"
    VALIDATION_FAILED = "VALIDATION_FAILED"

    # System events
    SYSTEM_STARTUP = "SYSTEM_STARTUP"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"
    SYSTEM_HEALTH_CHECK = "SYSTEM_HEALTH_CHECK"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    SYSTEM_WARNING = "SYSTEM_WARNING"
    SYSTEM_INFO = "SYSTEM_INFO"
    SYSTEM_DEBUG = "SYSTEM_DEBUG"

    # Resource events
    RESOURCE_CREATED = "RESOURCE_CREATED"
    RESOURCE_UPDATED = "RESOURCE_UPDATED"
    RESOURCE_DELETED = "RESOURCE_DELETED"
    RESOURCE_READ = "RESOURCE_READ"

    # API events
    API_REQUEST = "API_REQUEST"
    API_RESPONSE = "API_RESPONSE"
    API_ERROR = "API_ERROR"


class Logger_Structured(logging.Logger):
    """Enhanced logger with structured JSON output"""

    def __init__(self, name: str):
        super().__init__(name)

        if jsonlogger is not None:
            formatter = jsonlogger.JsonFormatter(
                "%(asctime)s %(name)s %(levelname)s %(message)s",
                json_ensure_ascii=False,
            )
        else:
            formatter = logging.Formatter(
                "%(asctime)s %(name)s %(levelname)s %(message)s"
            )

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        if not self.handlers:
            self.addHandler(console_handler)
        self.propagate = False
        self.setLevel(logging.INFO)

    def _prepare_extra(self, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Prepare structured log data"""
        structured_data = {
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "logger": self.name,
            "service": "scheduling",
        }

        if extra:
            structured_data.update(extra)

        return structured_data

    def info(self, msg: str, extra: Optional[Dict[str, Any]] = None, **kwargs):
        super().info(msg, extra=self._prepare_extra(extra), **kwargs)

    def error(
        self,
        msg: str,
        extra: Optional[Dict[str, Any]] = None,
        exc_info: bool = False,
        **kwargs,
    ):
        super().error(
            msg, extra=self._prepare_extra(extra), exc_info=exc_info, **kwargs
        )

    def warning(self, msg: str, extra: Optional[Dict[str, Any]] = None, **kwargs):
        super().warning(msg, extra=self._prepare_extra(extra), **kwargs)

    def debug(self, msg: str, extra: Optional[Dict[str, Any]] = None, **kwargs):
        super().debug(msg, extra=self._prepare_extra(extra), **kwargs)


# Global Instance
logger = Logger_Structured("api-service")


# ---- from infrastructure_adapters.py ----


# ---- from infrastructure_logger_adapter.py ----


from typing import Optional

from modules.shared.src.common.contract_adapter_port import LoggerPort
    Logger_Structured,
    LogEvent,
    logger as default_logger,
)


class StructuredLoggerAdapter:
    """
    Adapter wrapping Logger_Structured to satisfy LoggerPort protocol.

    Translates the domain's simple logging interface into
    the infrastructure's structured JSON logging with events.
    """

    def __init__(self, logger_instance: Optional[Logger_Structured] = None):
        self._logger = logger_instance or default_logger

    def debug(self, message: str, **context: object) -> None:
        """Log debug-level message."""
        extra = {"event": LogEvent.SYSTEM_DEBUG}
        if context:
            extra.update(context)
        self._logger.debug(message, extra=extra)

    def info(self, message: str, **context: object) -> None:
        """Log info-level message."""
        extra = {"event": LogEvent.SYSTEM_INFO}
        if context:
            extra.update(context)
        self._logger.info(message, extra=extra)

    def warning(self, message: str, **context: object) -> None:
        """Log warning-level message."""
        extra = {"event": LogEvent.SYSTEM_WARNING}
        if context:
            extra.update(context)
        self._logger.warning(message, extra=extra)

    def error(
        self,
        message: str,
        exception: Optional[BaseException] = None,
        **context: object,
    ) -> None:
        """Log error-level message with optional exception."""
        extra = {"event": LogEvent.SYSTEM_ERROR}
        if context:
            extra.update(context)
        self._logger.error(message, extra=extra, exc_info=exception is not None)

    def trace(self, message: str, **context: object) -> None:
        """Log trace-level message (most verbose). Maps to DEBUG."""
        extra = {"event": LogEvent.SYSTEM_DEBUG, "level": "TRACE"}
        if context:
            extra.update(context)
        self._logger.debug(message, extra=extra)


# ---- from infrastructure_system_monitor_adapter.py ----


from typing import Optional

import psutil


class PsutilSystemMonitor:
    """
    Adapter implementing SystemMonitorPort via psutil.

    Provides CPU, memory, and process-level resource monitoring.
    """

    def __init__(self):
        self._process = psutil.Process()

    def get_process_memory_rss(self) -> int:
        """Get the Resident Set Size (RSS) memory of the current process in bytes."""
        return self._process.memory_info().rss

    def get_virtual_memory_percent(self) -> float:
        """Get the current system-wide virtual memory usage percentage (0.0 - 100.0)."""
        return psutil.virtual_memory().percent

    def get_virtual_memory_available(self) -> int:
        """Get the amount of available virtual memory in bytes."""
        return psutil.virtual_memory().available

    def get_cpu_percent(self, interval: Optional[float] = None) -> float:
        """Get the current system-wide CPU usage percentage (0.0 - 100.0)."""
        return psutil.cpu_percent(interval=interval)

    def get_cpu_count(self) -> int:
        """Get the number of logical CPUs in the system."""
        return psutil.cpu_count() or 1

    def get_virtual_memory_total(self) -> int:
        """Get the total amount of virtual memory in bytes."""
        return psutil.virtual_memory().total

    def get_disk_usage(self, path: str) -> dict:
        """Get disk usage for the given path. Returns dict with free, total, used, percent."""
        usage = psutil.disk_usage(path)
        return {
            "free": usage.free,
            "total": usage.total,
            "used": usage.used,
            "percent": usage.percent,
        }


# ---- from infrastructure_system_time_adapter.py ----


import time

# UNRESOLVED: AdapterInfo
# UNRESOLVED: AdapterMixin
# UNRESOLVED: TimePort


class AdapterSystemTime(TimePort, AdapterMixin):
    """Standard time implementation using Python's time module."""

    def now(self) -> float:
        return time.time()

    def now_ms(self) -> int:
        return int(time.time() * 1000)

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def elapsed_since(self, start: float) -> float:
        return self.now() - start

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="System Time Adapter",
            version="1.0.0",
            library_name="time",
            library_version="Standard Library",
            capabilities=("epoch_time", "sleep", "stopwatch"),
        )

    def health_check(self) -> bool:
        """Time module is always available."""
        return True


# ---- from infrastructure_time_system_adapter.py ----


import time

# UNRESOLVED: TimePort


class SystemTimeAdapter:
    """
    Adapter implementing TimePort via Python's standard time module.
    """

    def now(self) -> float:
        """Get current time as Unix timestamp (seconds)."""
        return time.time()

    def now_ms(self) -> int:
        """Get current time in milliseconds."""
        return int(time.time() * 1000)

    def sleep(self, seconds: float) -> None:
        """Sleep for specified duration."""
        time.sleep(seconds)

    def elapsed_since(self, start: float) -> float:
        """Calculate elapsed time since start timestamp."""
        return time.time() - start


# ---- from infrastructure_null_notifier.py ----


from typing import Optional

from modules.shared.src.common.contract_adapter_port import NotificationPort
# UNRESOLVED: EventCallback, EventName, EventPayload — no modules.* equivalent found (src.core._01_taxonomy._05_contracts._01_ports.system.notification_port only)
from modules.system.src.contract_system_protocol import EventPayload
from modules.shared.src.common.contract_adapter_port import NotificationPort
from src.core._01_taxonomy._05_contracts._01_ports.system.notification_port import EventCallback, EventName  # UNRESOLVED


class NullNotifier(NotificationPort):
    """
    Null Object Pattern implementation for NotificationPort.
    Used when no actual notification service is required or configured.
    """

    def calculate_publish(
        self, event: EventName, data: Optional[EventPayload] = None
    ) -> None:
        pass

    def publish(self, event: EventName, data: Optional[EventPayload] = None) -> None:
        pass

    def calculate_subscribe(self, event: EventName, callback: EventCallback) -> None:
        pass

    def calculate_unsubscribe(self, event: EventName, callback: EventCallback) -> None:
        pass

    def calculate_clear_all(self) -> None:
        pass
