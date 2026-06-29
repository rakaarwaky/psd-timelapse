"""CLI output port — implemented by infrastructure."""

from abc import ABC, abstractmethod
from typing import Optional
from .taxonomy_cli_vo import CliMessageVO, CliTableHeadersVO, CliTableRowsVO, CliDefaultValueVO


class ICliPort(ABC):
    """Outbound port for CLI output operations."""
    
    @abstractmethod
    def print(self, message: CliMessageVO) -> None:
        """Print a message to the console."""
        ...
    
    @abstractmethod
    def print_error(self, message: CliMessageVO) -> None:
        """Print an error message to the console."""
        ...
    
    @abstractmethod
    def print_table(self, headers: CliTableHeadersVO, rows: CliTableRowsVO) -> None:
        """Print a table to the console."""
        ...
    
    @abstractmethod
    def prompt(self, message: CliMessageVO, default: Optional[CliDefaultValueVO] = None) -> CliMessageVO:
        """Prompt the user for input."""
        ...
