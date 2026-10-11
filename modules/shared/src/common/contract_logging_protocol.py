"""App logging port: the only legal way to write the rotating application log.

Implemented by ``modules/system/src/capabilities_system_logging.py`` and wired by
the root layer, which injects it into the capabilities that need an audit trail.
Capabilities may not import one another (AES201), so a capability receives this
port instead of reaching for the logging capability, and the layers that cannot
import a contract at all — Utility and Surface — resolve the very same
manager-held logger by name through the stdlib (merged-plan X-A1,
ARCHITECTURE.md § 12).
"""

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME


class IAppLoggerProtocol(ABC):
    """Append level-filtered records to the app log, never to a stream."""

    logger_name = LOGGER_NAME

    @abstractmethod
    def debug(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at DEBUG level."""
        ...

    @abstractmethod
    def info(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at INFO level."""
        ...

    @abstractmethod
    def warning(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at WARNING level."""
        ...

    @abstractmethod
    def error(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        """Write one record at ERROR level."""
        ...
