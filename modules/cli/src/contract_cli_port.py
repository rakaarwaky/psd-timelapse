"""CLI output port — implemented by infrastructure."""

from typing import Optional, Protocol
from .taxonomy_cli_vo import (
    CliMessageVO,
    CliTableHeadersVO,
    CliTableRowsVO,
    CliDefaultValueVO,
)


class ICliPort(Protocol):
    """Outbound port for CLI output operations."""

    def print(self, message: CliMessageVO) -> None:
        """Print a message to the console."""
        ...

    def print_error(self, message: CliMessageVO) -> None:
        """Print an error message to the console."""
        ...

    def print_table(self, headers: CliTableHeadersVO, rows: CliTableRowsVO) -> None:
        """Print a table to the console."""
        ...

    def prompt(
        self, message: CliMessageVO, default: Optional[CliDefaultValueVO] = None
    ) -> CliMessageVO:
        """Prompt the user for input."""
        ...
