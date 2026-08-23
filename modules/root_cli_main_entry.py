"""Local command-line entrypoint for PSD Timelapse developer workflows."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modules.cli.src.surface_cli_system_command import SystemCommand

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

USAGE = """Usage: psd-timelapse <command> [args]

Commands:
  scripting parse <file.psd>             Print ordered layer names
  scripting classify <file.psd>          Print layer classifications
  scripting validate <file.psd>          Print PSD dimensions and layer count
  scripting run-pipeline <file.psd>      Generate a Scripting manifest
  animator <file.psd|manifest.json>      Generate or inspect an Animator manifest
  compositor compose <file.psd> [--output path]
                                         Render a PSD to MP4 through System
  system run <file.psd> [--output path]  Run the local sequential controller
  system status                          Print local controller status
  system progress [run-id]               Print current run progress
  system cancel [run-id]                Cancel the active run
  system result [run-id]                Print terminal run evidence
  system retry [run-id]                 Retry the latest terminal run
  system config                         Print local System configuration
  init [target-dir]                     Initialize .psdtimelapse with XDG symlinks
  <file.psd>                            Default shorthand for system run

Options:
  -h, --help                            Show this usage block
"""


class CliUsageError(ValueError):
    """Raised when command syntax or arguments are invalid."""


class UnknownCommandError(CliUsageError):
    """Raised when a command or subcommand is not registered."""

    def __init__(self, command: str) -> None:
        super().__init__(f"unknown-command: {command}")


def _require_file(path: str) -> str:
    """Return an existing regular file or raise a mapped missing-file error."""
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    return path


def _print_json(value: object) -> None:
    """Print JSON diagnostics with deterministic indentation."""
    print(json.dumps(value, indent=2, default=str))


def _cmd_scripting(args: list[str]) -> int:
    """Dispatch Scripting diagnostics through its aggregate surface."""
    if len(args) != 2:
        raise CliUsageError(
            "Usage: scripting <parse|classify|validate|run-pipeline> <file.psd>"
        )
    subcommand, file_path = args
    _require_file(file_path)
    from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
    from modules.scripting.src.root_scripting_container import ScriptingContainer
    from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

    command = ScriptingCommand(ScriptingContainer().orchestrator)
    psd_path = PsdFilePathVO(value=file_path)
    if subcommand == "parse":
        return command.run_parse(psd_path)
    if subcommand == "classify":
        return command.run_classify(psd_path)
    if subcommand == "validate":
        return command.run_validate(psd_path)
    if subcommand == "run-pipeline":
        return command.run_pipeline(psd_path)
    raise UnknownCommandError(f"scripting {subcommand}")


def _cmd_animator(args: list[str]) -> int:
    """Dispatch Animator operations through typed aggregate surfaces."""
    if len(args) != 1:
        raise CliUsageError("Usage: animator <file.psd | manifest.json>")
    file_path = _require_file(args[0])
    from modules.animator.src.root_animator_container import AnimatorContainer
    from modules.cli.src.surface_cli_animator_command import AnimatorCommand
    from modules.shared.src.common.taxonomy_common_vo import FilePath

    command = AnimatorCommand(AnimatorContainer().orchestrator)
    if Path(file_path).suffix.lower() == ".json":
        return command.run_pipeline(FilePath(value=file_path))

    from modules.scripting.src.root_scripting_container import ScriptingContainer
    from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

    return command.run_psd_pipeline(
        PsdFilePathVO(value=file_path),
        scripting=ScriptingContainer().orchestrator,
    )


def _parse_render_args(args: list[str], usage: str) -> tuple[str, str | None]:
    if len(args) not in {2, 4}:
        raise CliUsageError(usage)
    input_path = _require_file(args[1])
    output_path = None
    if len(args) == 4:
        if args[2] != "--output":
            raise CliUsageError(usage)
        output_path = args[3]
    return input_path, output_path


def _handle_system_unary(
    command: SystemCommand, subcommand: str, args: list[str]
) -> int:
    if len(args) > 2:
        raise CliUsageError(f"Invalid arguments for system {subcommand}")
    job_id = args[1] if len(args) == 2 else None
    handlers = {
        "progress": command.run_progress,
        "cancel": command.run_cancel,
        "result": command.run_result,
        "retry": command.run_retry,
    }
    handler = handlers.get(subcommand)
    if handler is not None:
        return handler(job_id)
    raise UnknownCommandError(f"system {subcommand}")


def _cmd_system(args: list[str]) -> int:
    """Dispatch System lifecycle operations through its aggregate surface."""
    from modules.cli.src.surface_cli_system_command import SystemCommand
    from modules.system.src.root_system_container import SystemContainer

    if not args:
        raise CliUsageError(
            "Usage: system <run|status|progress|cancel|result|retry|config> [args]"
        )
    subcommand = args[0]
    command = SystemCommand(SystemContainer().orchestrator)
    if subcommand == "run":
        input_path, output_path = _parse_render_args(
            args, "Usage: system run <file.psd> [--output path]"
        )
        return command.run_render(input_path, output_path)
    if subcommand == "status":
        if len(args) != 1:
            raise CliUsageError("Invalid arguments for system status")
        return command.run_status()
    if subcommand == "config":
        if len(args) != 1:
            raise CliUsageError("Invalid arguments for system config")
        return command.run_config()
    if subcommand in {"progress", "cancel", "result", "retry"}:
        return _handle_system_unary(command, subcommand, args)
    raise UnknownCommandError(f"system {subcommand}")


def _cmd_compositor(args: list[str]) -> int:
    """Route the supported Compositor command through the System controller."""
    if not args or args[0] != "compose":
        raise CliUsageError("Usage: compositor compose <file.psd> [--output path]")
    input_path, output_path = _parse_render_args(
        args, "Usage: compositor compose <file.psd> [--output path]"
    )
    from modules.cli.src.surface_cli_system_command import SystemCommand
    from modules.system.src.root_system_container import SystemContainer

    return SystemCommand(SystemContainer().orchestrator).run_render(
        input_path, output_path
    )


def _cmd_init(args: list[str]) -> int:
    """Initialize local .psdtimelapse workspace with XDG symlinks."""
    if len(args) > 1:
        raise CliUsageError("Usage: init [target-dir]")
    target_dir = args[0] if args else None
    from modules.cli.src.surface_cli_system_command import SystemCommand
    from modules.system.src.root_system_container import SystemContainer

    return SystemCommand(SystemContainer().orchestrator).run_init(target_dir)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the local CLI and return a process-compatible status code."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in {"-h", "--help"}:
        print(USAGE)
        return 0
    if not args:
        print(USAGE)
        return 2
    try:
        command = args[0]
        if command == "init":
            return _cmd_init(args[1:])
        if command == "scripting":
            return _cmd_scripting(args[1:])
        if command == "animator":
            return _cmd_animator(args[1:])
        if command == "compositor":
            return _cmd_compositor(args[1:])
        if command == "system":
            return _cmd_system(args[1:])
        if os.path.isfile(command) and command.lower().endswith(".psd"):
            return _cmd_system(["run", command])
        raise UnknownCommandError(command)
    except CliUsageError as exc:
        print(f"Error: {exc}")
        return 2
    except FileNotFoundError as exc:
        print(f"Error: missing-file - {exc}")
        return 2
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
        print(f"Error: execution-failed - {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
