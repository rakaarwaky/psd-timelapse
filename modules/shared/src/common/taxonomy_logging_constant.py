"""App logging vocabulary: names, environment switches and rotation limits.

Only compile-time literals live here (AES401). The behaviour that reads them —
handler construction, level resolution and the rotating file itself — is the
app logging capability (``modules/system/src/capabilities_system_logging.py``)
behind the ``AppLoggerProtocol`` port, because Taxonomy must carry no side
effect (merged-plan X-A1).

The two statements at the bottom of this file are the one exception, and they
are forced by the AES201 import matrix rather than chosen: every layer that has
something worth logging resolves its logger through the stdlib manager (a
utility may import nothing but Taxonomy, so it cannot reach a capability), and
an unconfigured ``psd_timelapse`` logger would hand WARNING-and-above records to
``logging.lastResort``, which writes them to stderr — the console channel the
CLI and API surfaces own. Quarantining the logger at import keeps that channel
byte-identical until the capability configures it. See ARCHITECTURE.md § 12.
"""

import logging
from typing import Final

# ─── Logger identity ───
LOGGER_NAME: Final = "psd_timelapse"

# ─── Rotating file destination ───
LOG_FILE_NAME: Final = "psd-timelapse.log"
LOG_FILE_MAX_BYTES: Final = 5 * 1024 * 1024
LOG_FILE_BACKUP_COUNT: Final = 3

# ─── Environment switches ───
LOG_FILE_ENV_VAR: Final = "PSD_TL_LOG_FILE"
LOG_LEVEL_ENV_VAR: Final = "PSD_TL_LOG_LEVEL"
LOG_FILE_DISABLED_VALUE: Final = "0"
DEFAULT_LOG_LEVEL: Final = "INFO"

# ─── Record shape ───
LOG_FORMAT: Final = "%(asctime)s %(levelname)s %(name)s %(message)s"
VALID_LOG_LEVELS: Final = frozenset(
    {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
)

# ─── Stdlib-manager quarantine (AES201-forced minimum, ARCHITECTURE.md § 12) ───
logging.getLogger(LOGGER_NAME).addHandler(logging.NullHandler())
logging.getLogger(LOGGER_NAME).propagate = False

__all__ = [
    "DEFAULT_LOG_LEVEL",
    "LOGGER_NAME",
    "LOG_FILE_BACKUP_COUNT",
    "LOG_FILE_DISABLED_VALUE",
    "LOG_FILE_ENV_VAR",
    "LOG_FILE_MAX_BYTES",
    "LOG_FILE_NAME",
    "LOG_FORMAT",
    "LOG_LEVEL_ENV_VAR",
    "VALID_LOG_LEVELS",
]
