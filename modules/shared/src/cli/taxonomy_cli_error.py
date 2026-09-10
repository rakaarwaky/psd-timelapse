"""Domain error types for the PSD Timelapse CLI surface."""

from __future__ import annotations


class CliError(Exception):
    """Base exception for all CLI surface errors."""


class CliUsageError(CliError, ValueError):
    """Raised when command syntax or arguments are invalid."""


class UnknownCommandError(CliUsageError):
    """Raised when an unknown or unsupported CLI command is invoked."""

    def __init__(self, command: object = "") -> None:
        super().__init__(f"unknown-command: {command}")


class CliExecutionError(CliError, RuntimeError):
    """Raised when executing a CLI command fails unexpectedly."""


__all__ = [
    "CliError",
    "CliExecutionError",
    "CliUsageError",
    "UnknownCommandError",
]
