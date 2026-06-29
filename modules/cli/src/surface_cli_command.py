"""CLI command handler — entry point for CLI operations."""

from modules.cli.src.contract_cli_aggregate import ICliAggregate
from modules.cli.src.taxonomy_cli_vo import CliArgumentsVO, ResultVO


class CliCommand:
    """Handles CLI command execution."""
    
    def __init__(self, orchestrator: ICliAggregate):
        self._orchestrator = orchestrator
    
    def run(self, args: CliArgumentsVO) -> ResultVO:
        """Run a CLI command."""
        return self._orchestrator.execute(args)
