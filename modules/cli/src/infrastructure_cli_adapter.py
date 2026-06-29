"""CLI infrastructure adapter — implements ICliPort using Rich."""

from typing import Optional
from rich.console import Console
from rich.table import Table
from modules.cli.src.contract_cli_port import ICliPort
from modules.cli.src.taxonomy_cli_vo import CliMessageVO, CliTableHeadersVO, CliTableRowsVO, CliDefaultValueVO


class RichCliAdapter(ICliPort):
    """Rich-based CLI adapter implementation."""
    
    def __init__(self):
        self._console = Console()
    
    def print(self, message: CliMessageVO) -> None:
        """Print a message to the console."""
        self._console.print(message.value)
    
    def print_error(self, message: CliMessageVO) -> None:
        """Print an error message to the console."""
        self._console.print(f"[red]{message.value}[/red]")
    
    def print_table(self, headers: CliTableHeadersVO, rows: CliTableRowsVO) -> None:
        """Print a table to the console."""
        table = Table()
        
        for header in headers.values:
            table.add_column(header)
        
        for row in rows.values:
            table.add_row(*row)
        
        self._console.print(table)
    
    def prompt(self, message: CliMessageVO, default: Optional[CliDefaultValueVO] = None) -> CliMessageVO:
        """Prompt the user for input."""
        if default:
            prompt_text = f"{message.value} [{default.value}]: "
        else:
            prompt_text = f"{message.value}: "
        
        result = self._console.input(prompt_text)
        resolved = result if result else (default.value if default else "")
        return CliMessageVO(resolved)
