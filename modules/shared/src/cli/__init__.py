"""Shared CLI error taxonomy."""

from .taxonomy_cli_error import (
    CliError,
    CliExecutionError,
    CliMissingFileError,
    CliUsageError,
    UnknownCommandError,
)
from .taxonomy_cli_vo import CliErrorCode

__all__ = [
    "CliError",
    "CliErrorCode",
    "CliExecutionError",
    "CliMissingFileError",
    "CliUsageError",
    "UnknownCommandError",
]
