"""
Module: Adapter_StdLogger.py

Tujuan:
    Implementasi LoggerPort menggunakan modul logging standar Python.

Masalah:
    Dibutuhkan logging dasar yang kompatibel dengan standar library Python tanpa dependensi eksternal.

Solusi:
    Adapter_StdLogger membungkus pemanggilan logger.log, info, warn, dan error ke handler standar.
"""

import logging
from typing import Any

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    LoggerPort,
)


class AdapterStdLogger(LoggerPort, AdapterMixin):
    """
    Adapter for LoggerPort using Python's standard logging module.
    """

    def __init__(self, name: str = "App"):
        self._logger = logging.getLogger(name)
        # Ensure default handler if none exists
        if not self._logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            self._logger.addHandler(handler)
            self._logger.setLevel(logging.INFO)

    def debug(self, message: str, **context: Any) -> None:
        if context:
            message = f"{message} | {context}"
        self._logger.debug(message)

    def info(self, message: str, **context: Any) -> None:
        if context:
            message = f"{message} | {context}"
        self._logger.info(message)

    def warning(self, message: str, **context: Any) -> None:
        if context:
            message = f"{message} | {context}"
        self._logger.warning(message)

    def error(
        self, message: str, exception: Exception | None = None, **context: Any
    ) -> None:
        if context:
            message = f"{message} | {context}"
        self._logger.error(message, exc_info=exception)

    def trace(self, message: str, **context: Any) -> None:
        # Map trace to debug for standard logging
        if context:
            message = f"{message} | {context}"
        self._logger.debug(f"[TRACE] {message}")

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Standard Logger",
            version="1.0.0",
            library_name="logging",
            library_version="Standard Library",
            capabilities=("stdout_logging", "stderr_logging", "formatting"),
        )

    def health_check(self) -> bool:
        """Standard logging is part of Python stdlib."""
        return True
