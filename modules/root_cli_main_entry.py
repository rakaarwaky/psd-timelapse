"""CLI main entry point."""

import modules.root_legacy_helper
import sys
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommand
from modules.cli.src.taxonomy_cli_vo import CliArgumentsVO


def main():
    """Main CLI entry point."""
    container = CliContainer()
    command = CliCommand(container.orchestrator)
    
    args = sys.argv[1:]
    result = command.run(CliArgumentsVO(args))
    
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
