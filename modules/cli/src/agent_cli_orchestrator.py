"""CLI orchestration — coordinates CLI operations."""

from modules.cli.src.contract_cli_aggregate import ICliAggregate
from modules.cli.src.contract_cli_protocol import (
    CliProtocol,
    CliParserProtocol,
    CliFormatterProtocol,
)
from modules.cli.src.contract_cli_port import ICliPort
from modules.cli.src.taxonomy_cli_vo import (
    CliArgumentsVO,
    CliCommandNameVO,
    ResultVO,
    CliMessageVO,
    CliCommandListVO,
)


class CliOrchestrator(ICliAggregate):
    """Orchestrates CLI operations."""

    def __init__(
        self,
        protocol: CliProtocol,
        port: ICliPort,
        parser: CliParserProtocol,
        formatter: CliFormatterProtocol,
    ):
        self._protocol = protocol
        self._port = port
        self._parser = parser
        self._formatter = formatter

    def execute(self, args: CliArgumentsVO) -> ResultVO:
        """Execute a CLI command from args."""
        raw_args = args.values
        if not raw_args:
            return self._show_help()

        command_name = raw_args[0]
        command_args = raw_args[1:]

        # Find the command
        commands_vo = self._protocol.get_commands() if self._protocol else None
        commands = commands_vo.commands if commands_vo else []
        command = next((cmd for cmd in commands if cmd.name == command_name), None)

        if command is None:
            self._port.print_error(CliMessageVO(f"Unknown command: {command_name}"))
            return ResultVO(
                success=False, message=CliMessageVO(f"Unknown command: {command_name}")
            )

        # Parse arguments
        try:
            parsed_args_and_options = self._parser.parse(
                command, CliArgumentsVO(command_args)
            )
            positional = parsed_args_and_options.arguments
        except Exception as e:
            self._port.print_error(CliMessageVO(str(e)))
            return ResultVO(success=False, message=CliMessageVO(str(e)))

        # Execute command
        if self._protocol:
            result = self._protocol.execute_command(
                CliCommandNameVO(command_name), positional
            )
        else:
            result = ResultVO(
                success=False, message=CliMessageVO("No protocol implementation wired.")
            )

        # Format and display result
        output = self._formatter.format_result(result)
        self._port.print(output)

        return result

    def _show_help(self) -> ResultVO:
        """Show help for all commands."""
        commands_vo = (
            self._protocol.get_commands() if self._protocol else CliCommandListVO([])
        )
        help_text = self._formatter.format_command_list(commands_vo)
        self._port.print(help_text)
        return ResultVO(success=True, message=help_text)
