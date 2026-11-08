"""App logging capability: the rotating file log behind ``IAppLoggerProtocol``.

Writes records to ``XDGPaths.state_dir()/psd-timelapse.log`` (5 MiB x 3 backups)
and owns every side effect the app log needs: the ``PSD_TL_LOG_FILE`` /
``PSD_TL_LOG_LEVEL`` environment reads, the state-directory creation and the
rotating handler. All of that sat in ``taxonomy_logging_vo`` until merged-plan
X-A1 cut the utilities' dependency on it (ARCHITECTURE.md § 12).

Design contract, unchanged by the move:
- File output only. Console (stdout/stderr) is owned by the CLI/API surfaces;
  this module never attaches a stream handler and always sets
  ``propagate = False``, so console output stays byte-identical.
- ``PSD_TL_LOG_FILE=0`` disables the file handler entirely (a ``NullHandler``
  fallback keeps ``logging`` calls cheap and side-effect free).
- The logger is resolved through the stdlib manager, so there is exactly one
  process-wide object per name, no private registry here, and a plain
  ``logging.getLogger(LOGGER_NAME)`` lookup returns the same configured
  instance rather than a handler-less one that would leak records to stderr.
- Per-run JSONL evidence (``<data_dir>/<stem>-<ts>/log/<run-id>.jsonl``) is a
  separate PRD Observability artifact and is NOT handled here; the rotating app
  log stays request-id free.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from modules.shared.src.common.contract_logging_protocol import IAppLoggerProtocol
from modules.shared.src.common.taxonomy_logging_constant import (
    DEFAULT_LOG_LEVEL,
    LOG_FILE_BACKUP_COUNT,
    LOG_FILE_DISABLED_VALUE,
    LOG_FILE_ENV_VAR,
    LOG_FILE_MAX_BYTES,
    LOG_FILE_NAME,
    LOG_FORMAT,
    LOG_LEVEL_ENV_VAR,
    LOGGER_NAME,
    VALID_LOG_LEVELS,
)
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths


# ─── Block 1: Module Declaration ────────────────────────────────────────────────────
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

    # ─── Block 2: Module Contract ───────────────────────────────────────────────────────────────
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

    # ─── Block 3: Module Helpers ───────────────────────────────────────────────────


def log_file_path() -> Path:
    """Return the app-level rotating log path under the XDG state dir."""
    return XDGPaths.state_dir() / LOG_FILE_NAME


def file_logging_enabled() -> bool:
    """Return True unless PSD_TL_LOG_FILE=0 disables file logging."""
    return os.environ.get(LOG_FILE_ENV_VAR, "1") != LOG_FILE_DISABLED_VALUE


def _resolve_log_level() -> int:
    """Resolve log level from PSD_TL_LOG_LEVEL env var, default INFO (O-01)."""
    raw = os.environ.get(LOG_LEVEL_ENV_VAR, DEFAULT_LOG_LEVEL).strip().upper()
    if raw not in VALID_LOG_LEVELS:
        return logging.INFO
    return getattr(logging, raw)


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
    return handler


def _drop_quarantine_handlers(logger: logging.Logger) -> None:
    """Discard the placeholder handlers Taxonomy attaches to the app logger.

    ``taxonomy_logging_constant`` parks a ``NullHandler`` on ``psd_timelapse`` at
    import so an unconfigured process cannot spill records onto stderr
    (ARCHITECTURE.md § 12). Configuring the app log replaces that placeholder.
    """
    for handler in list(logger.handlers):
        if isinstance(handler, logging.NullHandler):
            logger.removeHandler(handler)


def _has_app_handler(logger: logging.Logger) -> bool:
    """Return True once a real (non-placeholder) handler owns this logger."""
    return any(
        not isinstance(handler, logging.NullHandler) for handler in logger.handlers
    )


def _configure(
    logger: logging.Logger,
    log_file: Path | None,
    max_bytes: int,
    backup_count: int,
) -> None:
    """Apply the app's logging settings to one manager-held logger, once.

    ``propagate`` is re-cleared here rather than trusted from the quarantine, and
    the check for an existing handler ignores placeholders: a logger holding only
    the Taxonomy ``NullHandler`` is still unconfigured, so the rotating file must
    be attached on top of it.
    """
    logger.propagate = False
    logger.setLevel(_resolve_log_level())
    if _has_app_handler(logger):
        return
    _drop_quarantine_handlers(logger)
    # Always end with at least one handler so calls never hit the root.
    handler = _build_handler(log_file, max_bytes, backup_count)
    logger.addHandler(handler if handler is not None else logging.NullHandler())


def app_logger(
    name: str = LOGGER_NAME,
    log_file: Path | None = None,
    max_bytes: int = LOG_FILE_MAX_BYTES,
    backup_count: int = LOG_FILE_BACKUP_COUNT,
) -> logging.Logger:
    """Return the process-wide app logger, configured once by the stdlib manager.

    The manager holds the single instance for *name*, so this is the same object
    any ``logging.getLogger(name)`` lookup returns.
    """
    logger = logging.getLogger(name)
    _configure(logger, log_file, max_bytes, backup_count)
    return logger


class CapabilitiesSystemLogging(IAppLoggerProtocol):
    """Adapt the stdlib rotating-file app logger to the injected logging port."""

    def __init__(
        self,
        name: str = LOGGER_NAME,
        log_file: Path | None = None,
        max_bytes: int = LOG_FILE_MAX_BYTES,
        backup_count: int = LOG_FILE_BACKUP_COUNT,
    ) -> None:
        self._logger = app_logger(
            name, log_file=log_file, max_bytes=max_bytes, backup_count=backup_count
        )

    def debug(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one DEBUG record."""
        self._logger.debug(message, *args, exc_info=exc_info)

    def info(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one INFO record."""
        self._logger.info(message, *args, exc_info=exc_info)

    def warning(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one WARNING record."""
        self._logger.warning(message, *args, exc_info=exc_info)

    def error(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one ERROR record."""
        self._logger.error(message, *args, exc_info=exc_info)

    def __repr__(self) -> str:
        return f"CapabilitiesSystemLogging({self._logger.name})"


__all__ = [
    "CapabilitiesSystemLogging",
    "DegradingRotatingFileHandler",
    "app_logger",
    "file_logging_enabled",
    "log_file_path",
]
