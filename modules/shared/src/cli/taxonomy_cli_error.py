"""Domain error types for the PSD Timelapse CLI surface."""

from __future__ import annotations

from modules.shared.src.cli.taxonomy_cli_vo import CliErrorCode


class CliError(Exception):
    """Base exception for all CLI surface errors."""

    code: CliErrorCode = CliErrorCode.EXECUTION_FAILED


class CliUsageError(CliError, ValueError):
    """Raised when command syntax or arguments are invalid."""

    code = CliErrorCode.USAGE_ERROR


class UnknownCommandError(CliUsageError):
    """Raised when an unknown or unsupported CLI command is invoked."""

    code = CliErrorCode.UNKNOWN_COMMAND

    def __init__(self, command: object = "") -> None:
        super().__init__(f"{self.code.value}: {command}")


class CliMissingFileError(CliError, FileNotFoundError):
    """Raised when a user supplied path is not an existing regular file."""

    code = CliErrorCode.MISSING_FILE


class CliExecutionError(CliError, RuntimeError):
    """Raised when executing a CLI command fails unexpectedly."""

    code = CliErrorCode.EXECUTION_FAILED


__all__ = [
    "CliError",
    "CliErrorCode",
    "CliExecutionError",
    "CliMissingFileError",
    "CliUsageError",
    "UnknownCommandError",
]
