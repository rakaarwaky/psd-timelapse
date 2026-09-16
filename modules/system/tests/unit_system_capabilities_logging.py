"""Unit tests for the app logging capability (the owner since merged-plan X-A1).

Every claim here was pinned against ``StructuredLogger`` in
``modules/shared/tests/unit_taxonomy_logging.py`` while the rotating file, the
environment switches and the handler lived in the Taxonomy layer. The behaviour
moved to ``modules/system/src/capabilities_system_logging.py``, so the locks
moved with it: same destinations, same rotation limits, same promise that the
app log never writes to a stream.
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from unittest.mock import patch

import pytest

from modules.shared.src.common.taxonomy_logging_constant import (
    LOG_FILE_BACKUP_COUNT,
    LOG_FILE_MAX_BYTES,
    LOGGER_NAME,
)
from modules.system.src.capabilities_system_logging import (
    CapabilitiesSystemLogging,
    app_logger,
    file_logging_enabled,
    log_file_path,
)


def _state_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Point the XDG state dir at *tmp_path* and clear the logging switches."""
    state = tmp_path / "state"
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    monkeypatch.delenv("PSD_TL_LOG_FILE", raising=False)
    monkeypatch.delenv("PSD_TL_LOG_LEVEL", raising=False)
    return state / "psd-timelapse"


def _rotating_handlers(logger: logging.Logger) -> list[logging.Handler]:
    return [h for h in logger.handlers if isinstance(h, RotatingFileHandler)]


class TestFileLoggingToggle:
    """PSD_TL_LOG_FILE gates the rotating file handler."""

    def test_enabled_by_default(self) -> None:
        """File logging is on when the env var is absent."""
        with patch.dict(os.environ, {}, clear=True):
            assert file_logging_enabled() is True

    def test_disabled_when_zero(self) -> None:
        """PSD_TL_LOG_FILE=0 disables file logging."""
        with patch.dict(os.environ, {"PSD_TL_LOG_FILE": "0"}, clear=True):
            assert file_logging_enabled() is False


class TestLoggerStructured:
    """The app logger writes to the XDG state dir and never to streams."""

    def test_writes_to_state_dir_log(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Records land in <state_dir>/psd-timelapse.log."""
        log_dir = _state_env(monkeypatch, tmp_path)
        assert log_file_path() == log_dir / "psd-timelapse.log"
        logger = app_logger("psd_timelapse_state")
        logger.info("hello state")
        logger.handlers[0].flush()
        content = (log_dir / "psd-timelapse.log").read_text(encoding="utf-8")
        assert "hello state" in content
        assert len(_rotating_handlers(logger)) == 1

    def test_env_disable_creates_no_file(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """PSD_TL_LOG_FILE=0 attaches no file handler and writes nothing."""
        log_dir = _state_env(monkeypatch, tmp_path)
        monkeypatch.setenv("PSD_TL_LOG_FILE", "0")
        logger = app_logger("psd_timelapse_off")
        logger.error("must not be written")
        assert _rotating_handlers(logger) == []
        assert not log_dir.exists()

    def test_no_stream_handlers_console_untouched(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """The logger never attaches stdout/stderr handlers: console is clean."""
        _state_env(monkeypatch, tmp_path)
        logger = app_logger("psd_timelapse_streams")
        assert logger.propagate is False
        assert logger.handlers
        for handler in logger.handlers:
            stream = getattr(handler, "stream", None)
            assert stream not in (sys.stdout, sys.stderr)

    def test_rotation_keeps_three_backups(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Rotation triggers at the requested size with 3 backups retained."""
        log_dir = _state_env(monkeypatch, tmp_path)
        logger = app_logger(
            "psd_timelapse_rotate",
            max_bytes=1024,
            backup_count=LOG_FILE_BACKUP_COUNT,
        )
        handler = _rotating_handlers(logger)[0]
        assert handler.maxBytes == 1024
        assert handler.backupCount == LOG_FILE_BACKUP_COUNT
        for index in range(80):
            logger.info("rotation probe %04d %s", index, "x" * 64)
        handler.close()
        files = sorted(p.name for p in log_dir.iterdir())
        assert files == [
            "psd-timelapse.log",
            "psd-timelapse.log.1",
            "psd-timelapse.log.2",
            "psd-timelapse.log.3",
        ]
        for path in log_dir.iterdir():
            assert path.stat().st_size <= 1024 + 200

    def test_default_rotation_limits(self) -> None:
        """Default handler rotates at 5 MB keeping 3 backups."""
        assert LOG_FILE_MAX_BYTES == 5 * 1024 * 1024
        assert LOG_FILE_BACKUP_COUNT == 3


class TestStdlibManagerOwnership:
    """The capability configures the one logger every layer resolves by name."""

    def test_app_logger_is_the_manager_held_object(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """``app_logger`` and a plain stdlib lookup return the same object."""
        _state_env(monkeypatch, tmp_path)
        configured = app_logger("psd_timelapse_shared")
        assert logging.getLogger("psd_timelapse_shared") is configured

    def test_configuration_replaces_the_taxonomy_placeholder(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """The rotating handler lands even though Taxonomy parked a NullHandler.

        Without the quarantine-aware check in ``_configure`` the placeholder
        would satisfy ``if logger.handlers`` and the app log would stay empty for
        the whole process.
        """
        log_dir = _state_env(monkeypatch, tmp_path)
        app = logging.getLogger(LOGGER_NAME)
        saved = (list(app.handlers), app.level, app.propagate)
        try:
            app.handlers[:] = [logging.NullHandler()]
            app.propagate = True
            logger = app_logger()
            assert logger is app
            assert len(_rotating_handlers(logger)) == 1
            assert logger.propagate is False
            logger.warning("quarantine replaced")
            logger.handlers[0].flush()
            content = (log_dir / "psd-timelapse.log").read_text(encoding="utf-8")
            assert "quarantine replaced" in content
        finally:
            for handler in list(app.handlers):
                if isinstance(handler, RotatingFileHandler):
                    handler.close()
                    app.removeHandler(handler)
            app.handlers[:] = saved[0]
            app.setLevel(saved[1])
            app.propagate = saved[2]

    def test_injected_port_writes_the_same_record(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """``CapabilitiesSystemLogging`` logs into the app log it configured."""
        log_dir = _state_env(monkeypatch, tmp_path)
        capability = CapabilitiesSystemLogging("psd_timelapse_port")
        capability.warning("injected port %s", "line")
        capability.error("injected error")
        app_logger("psd_timelapse_port").handlers[0].flush()
        content = (log_dir / "psd-timelapse.log").read_text(encoding="utf-8")
        assert "injected port line" in content
        assert "injected error" in content
