"""CLI output formatting logic — pure business logic."""

from modules.cli.src.contract_cli_protocol import CliFormatterProtocol
from modules.cli.src.taxonomy_cli_vo import ResultVO, CommandVO, CliMessageVO, CliCommandListVO


class CliFormatter(CliFormatterProtocol):
    """Formats CLI output for display."""
    
    def format_result(self, result: ResultVO) -> CliMessageVO:
        """Format a result for display."""
        if result.success:
            return result.message
        else:
            return CliMessageVO(f"Error: {result.message.value}")
    
    def format_command_list(self, commands: CliCommandListVO) -> CliMessageVO:
        """Format a list of commands for display."""
        lines = ["Available commands:", ""]
        
        for cmd in commands.commands:
            lines.append(f"  {cmd.name:<20} {cmd.description}")
        
        return CliMessageVO("\n".join(lines))
    
    def format_help(self, command: CommandVO) -> CliMessageVO:
        """Format help for a specific command."""
        lines = [
            f"Command: {command.name}",
            f"Description: {command.description}",
            "",
            "Arguments:",
        ]
        
        for arg in command.arguments:
            req = "required" if arg.required else "optional"
            lines.append(f"  {arg.name:<20} {arg.description} ({req})")
        
        lines.append("")
        lines.append("Options:")
        
        for opt in command.options:
            short = f"-{opt.short_name}, " if opt.short_name else "    "
            req = "required" if opt.required else "optional"
            lines.append(f"  {short}--{opt.name:<18} {opt.description} ({req})")
        
        return CliMessageVO("\n".join(lines))
