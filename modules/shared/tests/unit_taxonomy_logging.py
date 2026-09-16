"""Unit tests for the app logging vocabulary that stays in the Taxonomy layer.

The rotating file, the level resolution and the handler class moved to
``modules/system/src/capabilities_system_logging.py`` (merged-plan X-A1); the
claims about them moved to
``modules/system/tests/unit_system_capabilities_logging.py`` with them. What
remains pinned here is the vocabulary every layer imports by name, and the
quarantine Taxonomy must apply at import so an unconfigured process cannot write
to the console — the reason it is allowed to touch ``logging`` at all is
ARCHITECTURE.md § 12.
"""

import io
import logging
from contextlib import redirect_stderr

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


def test_vocabulary_matches_the_app_log_contract() -> None:
    """The names, switches and limits the app log is documented by."""
    assert LOGGER_NAME == "psd_timelapse"
    assert LOG_FILE_NAME == "psd-timelapse.log"
    assert LOG_FILE_MAX_BYTES == 5 * 1024 * 1024
    assert LOG_FILE_BACKUP_COUNT == 3
    assert LOG_FILE_ENV_VAR == "PSD_TL_LOG_FILE"
    assert LOG_LEVEL_ENV_VAR == "PSD_TL_LOG_LEVEL"
    assert LOG_FILE_DISABLED_VALUE == "0"
    assert DEFAULT_LOG_LEVEL == "INFO"
    assert VALID_LOG_LEVELS == frozenset(
        {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    )


def test_record_format_is_the_one_the_app_log_writes() -> None:
    """The line shape the operator greps for has not changed."""
    assert LOG_FORMAT == "%(asctime)s %(levelname)s %(name)s %(message)s"


def test_app_logger_is_quarantined_from_the_root_logger() -> None:
    """The named logger holds a handler and never propagates to the root."""
    app = logging.getLogger(LOGGER_NAME)
    assert app.propagate is False
    assert app.handlers, "an empty handler list lets logging.lastResort write"


def test_warning_before_configuration_reaches_no_stream() -> None:
    """A WARNING emitted with no capability wired stays off stdout/stderr."""
    app = logging.getLogger(LOGGER_NAME)
    console = io.StringIO()
    with redirect_stderr(console):
        app.warning("quarantine probe")
    assert console.getvalue() == ""
