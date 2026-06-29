"""CLI aggregate contract — implemented by agent orchestrator."""

from abc import ABC, abstractmethod
from .taxonomy_cli_vo import ResultVO, CliArgumentsVO


class ICliAggregate(ABC):
    """Aggregate facade combining CLI operations."""
    
    @abstractmethod
    def execute(self, args: CliArgumentsVO) -> ResultVO:
        """Execute a CLI command."""
        ...
