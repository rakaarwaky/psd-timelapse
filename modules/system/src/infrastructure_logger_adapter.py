"""
Module: Adapter_Logger.py

Purpose:
    Adapter that connects internal Logger with LoggerPort protocol.

Problem:
    Domain layer should not depend directly on specific infrastructure logging implementation.

Solution:
    StructuredLoggerAdapter implementation that wraps Logger_Structured to fulfill LoggerPort contract.
"""
from typing import Optional

from src.infrastructure._01_platform.protocol import LoggerPort
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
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
