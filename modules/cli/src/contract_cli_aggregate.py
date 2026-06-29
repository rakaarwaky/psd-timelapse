"""CLI aggregate contract — implemented by agent orchestrator."""

from typing import Protocol
from modules.cli.src.taxonomy_cli_vo import ResultVO, CliArgumentsVO


class CliAggregate(Protocol):
    """Aggregate facade combining CLI operations."""
    
    def execute(self, args: CliArgumentsVO) -> ResultVO:
        """Execute a CLI command."""
        ...
