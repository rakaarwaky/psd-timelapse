"""CLI main entry point."""

import sys
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommand
from modules.cli.src.taxonomy_cli_vo import CliArgumentsVO


def main():
    """Main CLI entry point."""
    args = sys.argv[1:]

    if args and args[0] == "scripting":
        import os
        import json
        from modules.scripting.src.root_scripting_container import ScriptingContainer
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO

        if len(args) < 3:
            print("Usage: python modules/root_cli_main_entry.py scripting [parse|classify|validate|run-pipeline] <file_path>")
            sys.exit(1)

        subcommand = args[1]
        file_path_str = args[2]

        if not os.path.exists(file_path_str):
            print(f"Error: File not found: {file_path_str}")
            sys.exit(1)

        file_path = PsdFilePathVO(value=file_path_str)
        container = ScriptingContainer()
        cmd = container.command

        try:
            if subcommand == "parse":
                res = cmd.run_parse(file_path)
            elif subcommand == "classify":
                res = cmd.run_classify(file_path)
            elif subcommand == "validate":
                res = cmd.run_validate(file_path)
            elif subcommand == "run-pipeline":
                res = cmd.run_pipeline(file_path)
            else:
                print(f"Unknown scripting subcommand: {subcommand}")
                print("Available subcommands: parse, classify, validate, run-pipeline")
                sys.exit(1)

            print(json.dumps(res, indent=2, default=str))
            sys.exit(0 if res.get("success") else 1)
        except Exception as e:
            print(f"Execution failed: {e}")
            sys.exit(1)

    container = CliContainer()
    command = CliCommand(container.orchestrator)

    result = command.run(CliArgumentsVO(args))

    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
