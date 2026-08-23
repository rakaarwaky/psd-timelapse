"""Local command-line entrypoint for PSD Timelapse developer workflows."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_debug_command import DebugCommand
from modules.cli.src.surface_cli_interactive_menu import InteractiveStudio
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.system.src.root_system_container import SystemContainer

USAGE = """Usage: psd-timelapse <command> [args]

Commands:
  scripting parse <file.psd>             Print ordered layer names
  scripting classify <file.psd>          Print layer classifications
  scripting validate <file.psd>          Print PSD dimensions and layer count
  scripting run-pipeline <file.psd>      Generate a Scripting manifest
  animator <file.psd|manifest.json>      Generate or inspect an Animator manifest
  compositor inspect <file.psd> [--json] Print scene coordinate metrics
  compositor compose <file.psd> [--output path]
                                         Render a PSD to MP4 through System
  debug inspect <file.psd> [--json]      Print 2.5D scene geometry metrics
  debug mockup <file.psd> [options]      Render mockup safe-zone debug frame(s)
  debug ui <file.psd> [options]          Render transparent Photoshop UI shell
  debug cursor <file.psd> [options]      Render cursor trail and brush ring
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

_HELP_FLAGS = frozenset({"-h", "--help"})
_PSD_SUFFIX = ".psd"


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


_SCRIPTING_RUNNERS: dict[str, Callable[[ScriptingCommand, PsdFilePathVO], int]] = {
    "parse": ScriptingCommand.run_parse,
    "classify": ScriptingCommand.run_classify,
    "validate": ScriptingCommand.run_validate,
    "run-pipeline": ScriptingCommand.run_pipeline,
}


def _cmd_scripting(args: list[str]) -> int:
    """Dispatch Scripting diagnostics through its aggregate surface."""
    if len(args) != 2:
        raise CliUsageError(
            "Usage: scripting <parse|classify|validate|run-pipeline> <file.psd>"
        )
    subcommand, file_path = args
    _require_file(file_path)
    runner = _SCRIPTING_RUNNERS.get(subcommand)
    if runner is None:
        raise UnknownCommandError(f"scripting {subcommand}")
    command = ScriptingCommand(ScriptingContainer().orchestrator)
    return runner(command, PsdFilePathVO(value=file_path))


def _cmd_animator(args: list[str]) -> int:
    """Dispatch Animator operations through typed aggregate surfaces."""
    if len(args) != 1:
        raise CliUsageError("Usage: animator <file.psd | manifest.json>")
    file_path = _require_file(args[0])
    command = AnimatorCommand(AnimatorContainer().orchestrator)
    if Path(file_path).suffix.lower() == ".json":
        return command.run_pipeline(FilePath(value=file_path))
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


def _handle_system_run(command: SystemCommand, args: list[str]) -> int:
    input_path, output_path = _parse_render_args(
        args, "Usage: system run <file.psd> [--output path]"
    )
    return command.run_render(input_path, output_path)


def _handle_system_status(command: SystemCommand, args: list[str]) -> int:
    if len(args) != 1:
        raise CliUsageError("Invalid arguments for system status")
    return command.run_status()


def _handle_system_config(command: SystemCommand, args: list[str]) -> int:
    if len(args) != 1:
        raise CliUsageError("Invalid arguments for system config")
    return command.run_config()


_SYSTEM_UNARY_RUNNERS: dict[str, Callable[[SystemCommand, str | None], int]] = {
    "progress": SystemCommand.run_progress,
    "cancel": SystemCommand.run_cancel,
    "result": SystemCommand.run_result,
    "retry": SystemCommand.run_retry,
}


def _handle_system_unary(command: SystemCommand, args: list[str]) -> int:
    if len(args) > 2:
        raise CliUsageError(f"Invalid arguments for system {args[0]}")
    job_id = args[1] if len(args) == 2 else None
    return _SYSTEM_UNARY_RUNNERS[args[0]](command, job_id)


def _system_handlers() -> dict[str, Callable[[SystemCommand, list[str]], int]]:
    """Build the System subcommand map; resolved at call time."""
    return {
        "run": _handle_system_run,
        "status": _handle_system_status,
        "config": _handle_system_config,
        "progress": _handle_system_unary,
        "cancel": _handle_system_unary,
        "result": _handle_system_unary,
        "retry": _handle_system_unary,
    }


def _cmd_system(args: list[str]) -> int:
    """Dispatch System lifecycle operations through its aggregate surface."""
    if not args:
        raise CliUsageError(
            "Usage: system <run|status|progress|cancel|result|retry|config> [args]"
        )
    handler = _system_handlers().get(args[0])
    if handler is None:
        raise UnknownCommandError(f"system {args[0]}")
    return handler(SystemCommand(SystemContainer().orchestrator), args)


def _cmd_compositor(args: list[str]) -> int:
    """Route Compositor commands through System controller or Debug inspector."""
    if not args or args[0] not in {"compose", "inspect"}:
        raise CliUsageError("Usage: compositor compose <file.psd> [--output path]")
    if args[0] == "inspect":
        if len(args) < 2:
            raise CliUsageError("Usage: compositor inspect <file.psd> [--json]")
        file_path = _require_file(args[1])
        json_out = "--json" in args[2:]
        return DebugCommand().run_inspect(PsdFilePathVO(value=file_path), json_output=json_out)
    input_path, output_path = _parse_render_args(
        args, "Usage: compositor compose <file.psd> [--output path]"
    )
    return SystemCommand(SystemContainer().orchestrator).run_render(
        input_path, output_path
    )


def _cmd_debug(args: list[str]) -> int:
    """Dispatch visual debugging, safe-area auditing, and geometry inspection."""
    if not args:
        raise CliUsageError(
            "Usage: debug <inspect|mockup|ui|cursor> <file.psd> [options]"
        )
    subcommand = args[0]
    subargs = args[1:]
    debug_cmd = DebugCommand()

    if subcommand == "inspect":
        if not subargs:
            raise CliUsageError("Usage: debug inspect <file.psd> [--json]")
        file_path = _require_file(subargs[0])
        json_out = "--json" in subargs
        return debug_cmd.run_inspect(PsdFilePathVO(value=file_path), json_output=json_out)

    if subcommand == "ui":
        if not subargs:
            raise CliUsageError("Usage: debug ui <file.psd> [--frame index] [--output path]")
        file_path = _require_file(subargs[0])
        frame_idx = 0
        output_path: Path | None = None
        i = 1
        while i < len(subargs):
            if subargs[i] == "--frame" and i + 1 < len(subargs):
                frame_idx = int(subargs[i + 1])
                i += 2
            elif subargs[i] == "--output" and i + 1 < len(subargs):
                output_path = Path(subargs[i + 1])
                i += 2
            else:
                i += 1
        return debug_cmd.run_ui(
            PsdFilePathVO(value=file_path), frame_index=frame_idx, output_path=output_path
        )

    if subcommand == "mockup":
        if not subargs:
            raise CliUsageError(
                "Usage: debug mockup <file.psd> [--frame index] [--output-dir dir] [--contact-sheet]"
            )
        file_path = _require_file(subargs[0])
        mockup_frame_idx: int | None = None
        mockup_out_dir: Path | None = None
        contact_sheet = "--contact-sheet" in subargs
        i = 1
        while i < len(subargs):
            if subargs[i] == "--frame" and i + 1 < len(subargs):
                mockup_frame_idx = int(subargs[i + 1])
                i += 2
            elif subargs[i] == "--output-dir" and i + 1 < len(subargs):
                mockup_out_dir = Path(subargs[i + 1])
                i += 2
            else:
                i += 1
        return debug_cmd.run_mockup(
            PsdFilePathVO(value=file_path),
            frame_index=mockup_frame_idx,
            output_dir=mockup_out_dir,
            contact_sheet=contact_sheet,
        )

    if subcommand == "cursor":
        if not subargs:
            raise CliUsageError("Usage: debug cursor <file.psd> [--frame index] [--output-dir dir]")
        file_path = _require_file(subargs[0])
        cursor_frame_idx: int | None = None
        cursor_out_dir: Path | None = None
        i = 1
        while i < len(subargs):
            if subargs[i] == "--frame" and i + 1 < len(subargs):
                cursor_frame_idx = int(subargs[i + 1])
                i += 2
            elif subargs[i] == "--output-dir" and i + 1 < len(subargs):
                cursor_out_dir = Path(subargs[i + 1])
                i += 2
            else:
                i += 1
        return debug_cmd.run_cursor(
            PsdFilePathVO(value=file_path), frame_index=cursor_frame_idx, output_dir=cursor_out_dir
        )

    raise UnknownCommandError(f"debug {subcommand}")


def _cmd_init(args: list[str]) -> int:
    """Initialize local .psdtimelapse workspace with XDG symlinks."""
    if len(args) > 1:
        raise CliUsageError("Usage: init [target-dir]")
    target_dir = args[0] if args else None
    return SystemCommand(SystemContainer().orchestrator).run_init(target_dir)


def _cli_handlers() -> dict[str, Callable[[list[str]], int]]:
    """Build the top-level command map; resolved at call time."""
    return {
        "init": _cmd_init,
        "scripting": _cmd_scripting,
        "animator": _cmd_animator,
        "compositor": _cmd_compositor,
        "debug": _cmd_debug,
        "system": _cmd_system,
    }


def _default_psd_handler(command: str) -> Callable[[list[str]], int]:
    def run_default(_args: list[str]) -> int:
        return _cmd_system(["run", command])

    return run_default


def _resolve_command_handler(command: str) -> Callable[[list[str]], int]:
    handler = _cli_handlers().get(command)
    if handler is not None:
        return handler
    if os.path.isfile(command) and command.lower().endswith(_PSD_SUFFIX):
        return _default_psd_handler(command)
    raise UnknownCommandError(command)


def build_studio() -> InteractiveStudio:
    """Compose the interactive studio from feature containers."""
    scripting_orchestrator = ScriptingContainer().orchestrator
    return InteractiveStudio(
        scripting_command=ScriptingCommand(scripting_orchestrator),
        animator_command=AnimatorCommand(AnimatorContainer().orchestrator),
        system_command=SystemCommand(SystemContainer().orchestrator),
        scripting_orchestrator=scripting_orchestrator,
    )


def run_studio() -> int:
    """Run the interactive loop until the user exits."""
    studio = build_studio()
    print(" Type a number to choose an option. Press Ctrl+C to exit.\n")
    while True:
        try:
            choice = studio.render_menu()
        except StopIteration:
            break
        result = studio.run_once(choice)
        if result is None:
            print("Goodbye!")
            break
    return 0


def _dispatch(args: list[str]) -> int:
    if args and args[0] in _HELP_FLAGS:
        print(USAGE)
        return 0
    if not args:
        # No arguments -> launch the interactive studio (guided mode).
        return run_studio()
    handler = _resolve_command_handler(args[0])
    return handler(args[1:])


def main(argv: Sequence[str] | None = None) -> int:
    """Run the local CLI and return a process-compatible status code."""
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        return _dispatch(args)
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
