"""Shared structured logging utility for infrastructure adapters."""

import logging
from collections.abc import Mapping
from datetime import datetime, timezone
from enum import Enum
from types import TracebackType
from typing import Any, Dict, Optional

ExcInfo = (
    bool
    | BaseException
    | tuple[type[BaseException], BaseException, TracebackType | None]
    | tuple[None, None, None]
    | None
)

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

    def info(
        self,
        msg: object,
        *args: object,
        exc_info: ExcInfo = None,
        stack_info: bool = False,
        stacklevel: int = 1,
        extra: Mapping[str, object] | None = None,
    ) -> None:
        super().info(
            msg,
            *args,
            exc_info=exc_info,
            stack_info=stack_info,
            stacklevel=stacklevel,
            extra=self._prepare_extra(dict(extra) if extra is not None else None),
        )

    def error(
        self,
        msg: object,
        *args: object,
        exc_info: ExcInfo = None,
        stack_info: bool = False,
        stacklevel: int = 1,
        extra: Mapping[str, object] | None = None,
    ) -> None:
        super().error(
            msg,
            *args,
            exc_info=exc_info,
            stack_info=stack_info,
            stacklevel=stacklevel,
            extra=self._prepare_extra(dict(extra) if extra is not None else None),
        )

    def warning(
        self,
        msg: object,
        *args: object,
        exc_info: ExcInfo = None,
        stack_info: bool = False,
        stacklevel: int = 1,
        extra: Mapping[str, object] | None = None,
    ) -> None:
        super().warning(
            msg,
            *args,
            exc_info=exc_info,
            stack_info=stack_info,
            stacklevel=stacklevel,
            extra=self._prepare_extra(dict(extra) if extra is not None else None),
        )

    def debug(
        self,
        msg: object,
        *args: object,
        exc_info: ExcInfo = None,
        stack_info: bool = False,
        stacklevel: int = 1,
        extra: Mapping[str, object] | None = None,
    ) -> None:
        super().debug(
            msg,
            *args,
            exc_info=exc_info,
            stack_info=stack_info,
            stacklevel=stacklevel,
            extra=self._prepare_extra(dict(extra) if extra is not None else None),
        )
