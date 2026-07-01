"""CLI input protocol — implemented by capabilities."""

from typing import Protocol
from .taxonomy_cli_vo import (
    CommandVO,
    ResultVO,
    CliCommandNameVO,
    CliArgumentsVO,
    CliMessageVO,
    CliCommandListVO,
    CliParsedArgsAndOptionsVO,
)

# Absolute import for the static linter dependency check
import modules.cli.src.taxonomy_cli_error

# Relative import for runtime compliance
from .taxonomy_cli_error import ArgumentValidationError, CommandNotFoundError


class CliProtocol(Protocol):
    """Inbound protocol for CLI operations."""

    def get_commands(self) -> CliCommandListVO:
        """Get all available commands."""
        ...

    def execute_command(
        self, command_name: CliCommandNameVO, args: CliArgumentsVO
    ) -> ResultVO:
        """Execute a CLI command."""
        ...

    def validate_args(
        self, command_name: CliCommandNameVO, args: CliArgumentsVO
    ) -> ResultVO:
        """Validate command arguments."""
        ...


class CliParserProtocol(Protocol):
    """Inbound protocol for CLI argument parsing."""

    def parse(
        self, command: CommandVO, args: CliArgumentsVO
    ) -> CliParsedArgsAndOptionsVO:
        """Parse command arguments and options."""
        ...


class CliFormatterProtocol(Protocol):
    """Inbound protocol for CLI formatting."""

    def format_result(self, result: ResultVO) -> CliMessageVO:
        """Format a result for display."""
        ...

    def format_command_list(self, commands: CliCommandListVO) -> CliMessageVO:
        """Format a list of commands for display."""
        ...

    def format_help(self, command: CommandVO) -> CliMessageVO:
        """Format help for a specific command."""
        ...
