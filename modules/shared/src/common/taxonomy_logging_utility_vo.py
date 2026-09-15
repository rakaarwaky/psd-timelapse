"""App-level structured logging utility (taxonomy layer).

Writes rotating log records to the XDG state directory
(``XDGPaths.state_dir()/psd-timelapse.log``, 5 MB x 3 backups).

Design contract:
- File output only. Console (stdout/stderr) is owned by the CLI/API
  surfaces; this module never attaches a stream handler, so console
  output stays byte-identical.
- ``PSD_TL_LOG_FILE=0`` disables the file handler entirely (NullHandler
  fallback keeps ``logging`` calls cheap and side-effect free).
- Per-run JSONL evidence (``<data_dir>/<stem>-<ts>/log/<run-id>.jsonl``)
  is a separate PRD Observability artifact and is NOT handled here.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.utility_common_request_context import (
    current_request_id,
)

# ─── Logging constants ───
LOGGER_NAME = "psd_timelapse"
LOG_FILE_NAME = "psd-timelapse.log"
LOG_FILE_MAX_BYTES = 5 * 1024 * 1024
LOG_FILE_BACKUP_COUNT = 3
LOG_FILE_ENV_VAR = "PSD_TL_LOG_FILE"
LOG_LEVEL_ENV_VAR = "PSD_TL_LOG_LEVEL"
LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s rid=%(request_id)s"
_VALID_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})

_LOGGERS: dict[str, Logger_Structured] = {}


class RequestIdFilter(logging.Filter):
    """Attach the serving request identifier to every record that passes.

    The rotating app log is a non-run writer: unlike the per-run evidence file
    it outlives any single run, so correlation comes from the context variable
    the surface binds per request. ``"-"`` marks records written while no
    request is bound (start-up, CLI, worker threads before rebinding).
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """Stamp the record; never drop it."""
        record.request_id = current_request_id() or "-"
        return True


class DegradingRotatingFileHandler(RotatingFileHandler):
    """Rotating file handler that degrades to a no-op when a write fails.

    ``RotatingFileHandler`` raises inside ``emit`` when the partition fills or
    rotation cannot rename its files. ``logging`` routes that through
    ``handleError``, which prints a traceback to stderr for every record —
    inside a render thread that is noise on the caller's own output channel.
    Failures here are counted and dropped instead, per the same rule the per-run
    evidence writer follows: observability must not change the run result.
    """

    raiseExceptions = False

    def __init__(
        self,
        filename: str | os.PathLike[str],
        maxBytes: int = 0,
        backupCount: int = 0,
        encoding: str | None = None,
    ) -> None:
        super().__init__(
            filename, maxBytes=maxBytes, backupCount=backupCount, encoding=encoding
        )
        self.emit_failures = 0

    def handleError(self, record: logging.LogRecord) -> None:
        """Count the dropped record without writing to stderr or raising."""
        self.emit_failures += 1


def log_file_path() -> Path:
    """Return the app-level rotating log path under the XDG state dir."""
    return XDGPaths.state_dir() / LOG_FILE_NAME


def file_logging_enabled() -> bool:
    """Return True unless PSD_TL_LOG_FILE=0 disables file logging."""
    return os.environ.get(LOG_FILE_ENV_VAR, "1") != "0"


def _resolve_log_level() -> int:
    """Resolve log level from PSD_TL_LOG_LEVEL env var, default INFO (O-01)."""
    raw = os.environ.get(LOG_LEVEL_ENV_VAR, "INFO").strip().upper()
    if raw not in _VALID_LEVELS:
        return logging.INFO
    return getattr(logging, raw)


class Logger_Structured(logging.Logger):
    """Application logger writing only to the XDG state rotating file."""

    def __init__(
        self,
        name: str = LOGGER_NAME,
        log_file: Path | None = None,
        max_bytes: int = LOG_FILE_MAX_BYTES,
        backup_count: int = LOG_FILE_BACKUP_COUNT,
    ) -> None:
        super().__init__(name)
        self.propagate = False
        self.setLevel(_resolve_log_level())
        if self.handlers:
            return
        handler = self._build_handler(log_file, max_bytes, backup_count)
        # Always end with at least one handler so calls never hit the root.
        self.addHandler(handler if handler is not None else logging.NullHandler())

    @staticmethod
    def _build_handler(
        log_file: Path | None,
        max_bytes: int,
        backup_count: int,
    ) -> DegradingRotatingFileHandler | None:
        """Create the rotating file handler, or None when disabled/unwritable."""
        if not file_logging_enabled():
            return None
        path = log_file if log_file is not None else log_file_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            handler = DegradingRotatingFileHandler(
                path, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
            )
        except OSError:
            return None
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        handler.addFilter(RequestIdFilter())
        return handler


def get_logger(name: str = LOGGER_NAME) -> Logger_Structured:
    """Return the shared app logger, creating its file handler once."""
    logger = _LOGGERS.get(name)
    if logger is None:
        logger = Logger_Structured(name)
        _LOGGERS[name] = logger
    return logger


__all__ = [
    "LOGGER_NAME",
    "LOG_FILE_BACKUP_COUNT",
    "LOG_FILE_ENV_VAR",
    "LOG_FILE_MAX_BYTES",
    "LOG_FILE_NAME",
    "LOG_FORMAT",
    "DegradingRotatingFileHandler",
    "Logger_Structured",
    "file_logging_enabled",
    "get_logger",
    "log_file_path",
]
