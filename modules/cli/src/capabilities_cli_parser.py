"""CLI argument parsing logic — pure business logic."""

from typing import List, Optional
from modules.cli.src.contract_cli_protocol import CliParserProtocol
from modules.cli.src.taxonomy_cli_vo import CommandVO, OptionVO, CliArgumentsVO, CliParsedOptionsVO, CliMessageVO, CliParsedArgsAndOptionsVO
from modules.cli.src.taxonomy_cli_error import ArgumentValidationError


class CliParser(CliParserProtocol):
    """Parses CLI arguments and options."""
    
    def parse(self, command: CommandVO, args: CliArgumentsVO) -> CliParsedArgsAndOptionsVO:
        """
        Parse command arguments and options.
        
        Returns:
            CliParsedArgsAndOptionsVO
        """
        raw_args = args.values
        positional = []
        options = {}
        i = 0
        
        while i < len(raw_args):
            arg = raw_args[i]
            
            if arg.startswith("--"):
                # Long option
                option_name = arg[2:]
                option = self._find_option(command, option_name)
                if option is None:
                    raise ArgumentValidationError.create(
                        CliMessageVO(f"Unknown option: {arg}")
                    )
                
                if i + 1 < len(raw_args) and not raw_args[i + 1].startswith("-"):
                    options[option_name] = raw_args[i + 1]
                    i += 2
                else:
                    options[option_name] = option.default or "true"
                    i += 1
            elif arg.startswith("-") and len(arg) == 2:
                # Short option
                short_name = arg[1:]
                option = self._find_option_by_short(command, short_name)
                if option is None:
                    raise ArgumentValidationError.create(
                        CliMessageVO(f"Unknown option: {arg}")
                    )
                
                if i + 1 < len(raw_args) and not raw_args[i + 1].startswith("-"):
                    options[option.name] = raw_args[i + 1]
                    i += 2
                else:
                    options[option.name] = option.default or "true"
                    i += 1
            else:
                # Positional argument
                positional.append(arg)
                i += 1
        
        # Validate required arguments
        self._validate_arguments(command, positional)
        
        parsed_options = CliParsedOptionsVO(options)
        return CliParsedArgsAndOptionsVO(CliArgumentsVO(positional), parsed_options)
    
    def _find_option(self, command: CommandVO, name: str) -> Optional[OptionVO]:
        """Find option by long name."""
        for option in command.options:
            if option.name == name:
                return option
        return None
    
    def _find_option_by_short(self, command: CommandVO, short_name: str) -> Optional[OptionVO]:
        """Find option by short name."""
        for option in command.options:
            if option.short_name == short_name:
                return option
        return None
    
    def _validate_arguments(self, command: CommandVO, args: List[str]) -> None:
        """Validate required arguments are present."""
        required_count = sum(1 for arg in command.arguments if arg.required)
        if len(args) < required_count:
            raise ArgumentValidationError.create(
                CliMessageVO(f"Missing required arguments. Expected {required_count}, got {len(args)}")
            )
