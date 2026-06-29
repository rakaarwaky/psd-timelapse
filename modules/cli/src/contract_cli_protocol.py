"""CLI input protocol — implemented by capabilities."""

from abc import ABC, abstractmethod
from .taxonomy_cli_vo import (
    CommandVO, ResultVO, CliCommandNameVO, CliArgumentsVO, CliMessageVO,
    CliCommandListVO, CliParsedArgsAndOptionsVO
)


class ICliProtocol(ABC):
    """Inbound protocol for CLI operations."""
    
    @abstractmethod
    def get_commands(self) -> CliCommandListVO:
        """Get all available commands."""
        ...
    
    @abstractmethod
    def execute_command(self, command_name: CliCommandNameVO, args: CliArgumentsVO) -> ResultVO:
        """Execute a CLI command."""
        ...
    
    @abstractmethod
    def validate_args(self, command_name: CliCommandNameVO, args: CliArgumentsVO) -> ResultVO:
        """Validate command arguments."""
        ...


class ICliParserProtocol(ABC):
    """Inbound protocol for CLI argument parsing."""
    
    @abstractmethod
    def parse(self, command: CommandVO, args: CliArgumentsVO) -> CliParsedArgsAndOptionsVO:
        """Parse command arguments and options."""
        ...


class ICliFormatterProtocol(ABC):
    """Inbound protocol for CLI formatting."""
    
    @abstractmethod
    def format_result(self, result: ResultVO) -> CliMessageVO:
        """Format a result for display."""
        ...
    
    @abstractmethod
    def format_command_list(self, commands: CliCommandListVO) -> CliMessageVO:
        """Format a list of commands for display."""
        ...
    
    @abstractmethod
    def format_help(self, command: CommandVO) -> CliMessageVO:
        """Format help for a specific command."""
        ...
