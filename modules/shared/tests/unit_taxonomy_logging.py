"""Unit tests for the app-level rotating logger (taxonomy layer)."""

import os
import sys
import unittest
from logging.handlers import RotatingFileHandler
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from modules.shared.src.common.taxonomy_logging_utility_vo import (
    LOG_FILE_BACKUP_COUNT,
    LOG_FILE_MAX_BYTES,
    Logger_Structured,
    file_logging_enabled,
    log_file_path,
)


class TestFileLoggingToggle(unittest.TestCase):
    """PSD_TL_LOG_FILE gates the rotating file handler."""

    def test_enabled_by_default(self):
        """File logging is on when the env var is absent."""
        with patch.dict(os.environ, {}, clear=True):
            self.assertTrue(file_logging_enabled())

    def test_disabled_when_zero(self):
        """PSD_TL_LOG_FILE=0 disables file logging."""
        with patch.dict(os.environ, {"PSD_TL_LOG_FILE": "0"}, clear=True):
            self.assertFalse(file_logging_enabled())


class TestLoggerStructured(unittest.TestCase):
    """The app logger writes to the XDG state dir and never to streams."""

    def _rotating_handlers(self, logger: Logger_Structured):
        return [h for h in logger.handlers if isinstance(h, RotatingFileHandler)]

    def test_writes_to_state_dir_log(self):
        """Records land in <state_dir>/psd-timelapse.log."""
        with TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            with patch.dict(
                os.environ, {"XDG_STATE_HOME": str(state)}, clear=True
            ):
                self.assertEqual(log_file_path(), state / "psd-timelapse" / "psd-timelapse.log")
                logger = Logger_Structured("psd_timelapse_state")
                logger.info("hello state")
            content = (state / "psd-timelapse" / "psd-timelapse.log").read_text(
                encoding="utf-8"
            )
            self.assertIn("hello state", content)
            self.assertEqual(len(self._rotating_handlers(logger)), 1)

    def test_env_disable_creates_no_file(self):
        """PSD_TL_LOG_FILE=0 attaches no file handler and writes nothing."""
        with TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            env = {"XDG_STATE_HOME": str(state), "PSD_TL_LOG_FILE": "0"}
            with patch.dict(os.environ, env, clear=True):
                logger = Logger_Structured("psd_timelapse_off")
                logger.error("must not be written")
            self.assertEqual(self._rotating_handlers(logger), [])
            self.assertFalse((state / "psd-timelapse").exists())

    def test_no_stream_handlers_console_untouched(self):
        """The logger never attaches stdout/stderr handlers: console is clean."""
        with TemporaryDirectory() as tmp:
            env = {"XDG_STATE_HOME": str(Path(tmp) / "state")}
            with patch.dict(os.environ, env, clear=True):
                logger = Logger_Structured("psd_timelapse_streams")
                self.assertFalse(logger.propagate)
                self.assertTrue(logger.handlers)
                for handler in logger.handlers:
                    stream = getattr(handler, "stream", None)
                    self.assertNotIn(stream, (sys.stdout, sys.stderr))

    def test_rotation_keeps_three_backups(self):
        """Rotation triggers at LOG_FILE_MAX_BYTES with 3 backups retained."""
        with TemporaryDirectory() as tmp:
            env = {"XDG_STATE_HOME": str(Path(tmp) / "state")}
            with patch.dict(os.environ, env, clear=True):
                logger = Logger_Structured(
                    "psd_timelapse_rotate",
                    max_bytes=1024,
                    backup_count=LOG_FILE_BACKUP_COUNT,
                )
                handler = self._rotating_handlers(logger)[0]
                self.assertEqual(handler.maxBytes, 1024)
                self.assertEqual(handler.backupCount, LOG_FILE_BACKUP_COUNT)
                for index in range(80):
                    logger.info("rotation probe %04d %s", index, "x" * 64)
                handler.close()
            log_dir = Path(tmp) / "state" / "psd-timelapse"
            files = sorted(p.name for p in log_dir.iterdir())
            self.assertEqual(
                files,
                [
                    "psd-timelapse.log",
                    "psd-timelapse.log.1",
                    "psd-timelapse.log.2",
                    "psd-timelapse.log.3",
                ],
            )
            for path in log_dir.iterdir():
                self.assertLessEqual(path.stat().st_size, 1024 + 200)

    def test_default_rotation_limits(self):
        """Default handler rotates at 5 MB keeping 3 backups."""
        self.assertEqual(LOG_FILE_MAX_BYTES, 5 * 1024 * 1024)
        self.assertEqual(LOG_FILE_BACKUP_COUNT, 3)


if __name__ == "__main__":
    unittest.main()
