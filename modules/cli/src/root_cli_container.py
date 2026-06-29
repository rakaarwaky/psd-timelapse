"""DI container — wires all CLI-related dependencies."""

from modules.cli.src.infrastructure_cli_adapter import CliPortAdapter
from modules.cli.src.capabilities_cli_parser import CliParser
from modules.cli.src.capabilities_cli_formatter import CliFormatter
from modules.cli.src.agent_cli_orchestrator import CliAggregateOrchestrator


class CliContainer:
    """DI container for CLI module."""
    
    def __init__(self):
        # Create infrastructure
        self._port = CliPortAdapter()
        
        # Create capabilities
        self._parser = CliParser()
        self._formatter = CliFormatter()
        
        # Create protocol (placeholder - will be implemented per feature)
        self._protocol = None
        
        # Create agent
        self._orchestrator = CliAggregateOrchestrator(
            protocol=self._protocol,
            port=self._port,
            parser=self._parser,
            formatter=self._formatter,
        )
    
    @property
    def orchestrator(self) -> CliAggregateOrchestrator:
        return self._orchestrator
    
    @property
    def port(self) -> CliPortAdapter:
        return self._port
