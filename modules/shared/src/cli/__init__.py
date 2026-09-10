"""Shared CLI error taxonomy."""

from .taxonomy_cli_error import (
    CliError,
    CliExecutionError,
    CliUsageError,
    UnknownCommandError,
)

__all__ = [
    "CliError",
    "CliExecutionError",
    "CliUsageError",
    "UnknownCommandError",
]
