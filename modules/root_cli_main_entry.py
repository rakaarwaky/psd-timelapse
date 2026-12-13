"""Local command-line entrypoint for PSD Timelapse developer workflows."""

from __future__ import annotations

import json
import logging
import os
import signal as _signal
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from types import FrameType
from typing import TYPE_CHECKING

_REPO_ROOT = Path(__file__).resolve().parent.parent
try:
    import modules as _packages_root

    # Editable installs resolve `modules` back to this checkout, so the insert
    # below is dead code there; a standalone install must not shadow the tree.
    _ROOT_INSTALLED = (
        Path(_packages_root.__file__).resolve().parent.parent == _REPO_ROOT
    )
except ImportError:
    _ROOT_INSTALLED = False
if not _ROOT_INSTALLED and str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.animator.src.taxonomy_animator_error import AnimatorError
from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_diagnostics_command import DiagnosticsCommand
from modules.cli.src.surface_cli_interactive_command import InteractiveStudio
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.cli.src.taxonomy_cli_error import (
    CliError,
    CliExecutionError,
    CliMissingFileError,
    CliUsageError,
    UnknownCommandError,
)
from modules.compositor.src.taxonomy_compositor_error import CompositorError
from modules.renderer.src.taxonomy_renderer_error import RendererError
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.scripting.src.taxonomy_scripting_error import PsdValidationError
from modules.shared.src.taxonomy_common_error import (
    CommonDomainError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.utility_common_request_context import (
    REQUEST_ID_ENV_VAR,
    bind_request_id,
    reset_request_id,
)
from modules.system.src.capabilities_system_logging import app_logger
from modules.system.src.root_system_container import SystemContainer

if TYPE_CHECKING:
    from modules.cli.src.surface_cli_debug_command import DebugCommand

#: The app logger the root configures below in ``main()``; every layer reaches the
#: same stdlib-manager object by name (ARCHITECTURE.md § 12).
_LOGGER = logging.getLogger(LOGGER_NAME)

_ACTIVE_ORCHESTRATOR: SystemContainer | None = None
_SHUTDOWN_REQUESTED = False

#: What a cancel on the shutdown path may hit: every declared domain/controller
#: failure, plus the I/O and thread errors a wedged worker can surface. They are
#: logged, never swallowed, so a stuck cancel stays visible (R-01).
_SHUTDOWN_FAILURES: tuple[type[Exception], ...] = (
    CommonDomainError,
    OSError,
    RuntimeError,
)


def _cancel_active_render() -> None:
    """Ask an active run to stop; without one there is nothing to cancel."""
    if _ACTIVE_ORCHESTRATOR is None:
        return
    try:
        _ACTIVE_ORCHESTRATOR.orchestrator.cancel_render()
    except _SHUTDOWN_FAILURES as exc:
        _LOGGER.error("cancel-on-shutdown-failed: %s", exc)


def _install_signal_handlers() -> None:
    """Register SIGTERM/SIGINT to gracefully cancel an active render (R-01).

    The first signal cancels and unwinds the running command as a
    ``KeyboardInterrupt``, so the orchestrator records a CANCELLED result,
    flushes its evidence, and the non-daemon worker is joined on the way out.
    The second signal leaves immediately: the worker is deliberately non-daemon,
    so a wedged FFmpeg child would otherwise hold the process open forever.
    """

    def _handler(signum: int, frame: FrameType | None) -> None:
        global _SHUTDOWN_REQUESTED
        if _SHUTDOWN_REQUESTED:
            _LOGGER.error("forced-exit: second shutdown signal received")
            os._exit(1)
        _SHUTDOWN_REQUESTED = True
        _cancel_active_render()
        raise KeyboardInterrupt from None

    _signal.signal(_signal.SIGTERM, _handler)
    _signal.signal(_signal.SIGINT, _handler)


USAGE = """Usage: psd-timelapse <command> [args] [--flags]

Commands:
  render -i <input.psd> [-o <output.mp4>] [--cpu|--gpu] [--wait] [--png]
                                           Start a PSD render; returns the job ID
                                           immediately. If a render is active the
                                           new request is queued. Use --wait to
                                           poll progress in the terminal.
  job list                                List all active, queued, and terminal
                                          jobs, oldest first.
  job status --id <run-id>               Poll status of one job by ID.
  job cancel --id <run-id>               Cancel one active or queued job.
  debug <mockup|ui|cursor|inspect> <file.psd> [options]
                                         Render visual debugging frames and
                                         safe-area audits
  account <create|list|delete> [username]
                                         Manage user accounts (backend-only)
  init [target-dir]                      Initialize .psdtimelapse direct symlink
                                         to XDG data

Flags:
  -i, --input <path>                     PSD input file (required for render)
  -o, --output <path>                    Output destination path (optional)
  --cpu                                  Force CPU software rasterizer (Pillow)
  --gpu                                  Force GPU rasterizer (EGL/PyOpenGL); fails if unavailable
  -f, --frame <int>                      Target frame index for debug frame render
      --config <path>                    JSON render configuration (default: auto-discover)
      --contact-sheet                    Generate contact sheet for debug frames
      --wait                             Wait for render completion and stream progress
      --png                              Export PNG frame sequence (frame_%06d.png) instead of MP4
      --id <run-id>                      Job ID for job status/cancel
  -h, --help                             Show this help message

Environment:
  PSD_REQUEST_ID=<id>                    Correlation id stamped into the app
                                         log and per-run evidence (generated)
"""

_HELP_FLAGS = frozenset({"-h", "--help"})

_CONFIG_FLAG = "--config"

_CONFIG_ENV_VAR = "PSD_TIMELAPSE_CONFIG"


def _require_file(path: str) -> str:
    """Return an existing regular file or raise a mapped missing-file error."""
    if not os.path.isfile(path):
        raise CliMissingFileError(path)
    return path


def _take_config_path(args: list[str]) -> FilePath | None:
    """Remove a --config value from args, falling back to $PSD_TIMELAPSE_CONFIG."""
    for index, arg in enumerate(args):
        if arg != _CONFIG_FLAG and not arg.startswith(f"{_CONFIG_FLAG}="):
            continue
        if arg == _CONFIG_FLAG:
            if index + 1 >= len(args):
                raise CliUsageError(f"Usage: {_CONFIG_FLAG} <path>")
            value = args[index + 1]
            del args[index : index + 2]
        else:
            value = arg.partition("=")[2]
            del args[index]
        if not value.strip():
            raise CliUsageError(f"Usage: {_CONFIG_FLAG} <path>")
        return FilePath(value=_require_file(value))
    environment = os.environ.get(_CONFIG_ENV_VAR)
    if environment:
        return FilePath(value=_require_file(environment))
    return None


def _system_container(
    config_path: FilePath | None,
    *,
    raster_backend: str | None = None,
) -> SystemContainer:
    """Compose the system container, reporting configuration faults as usage errors."""
    global _ACTIVE_ORCHESTRATOR
    try:
        container = SystemContainer(
            config_path=config_path,
            raster_backend=raster_backend,
        )
        container.configuration.load()
    except ConfigurationError as error:
        raise CliUsageError(str(error)) from error
    _ACTIVE_ORCHESTRATOR = container
    return container


def _print_json(value: object) -> None:
    """Print JSON diagnostics with deterministic indentation."""
    print(json.dumps(value, indent=2, default=str))


# =============================================================================
# 1. RENDER START
# =============================================================================


def _cmd_render(args: list[str]) -> int:
    """Start a PSD render; queue behind an active job when one is in flight."""
    return _render_start(args)


def _render_start(args: list[str]) -> int:
    """Start a PSD render; queue behind an active job when one is in flight."""
    config_path = _take_config_path(args)
    input_path: str | None = None
    output_path: str | None = None
    wait = False
    png_sequence = False
    force_backend: str | None = None

    idx = 0
    while idx < len(args):
        arg = args[idx]
        if arg in {"-i", "--input"} and idx + 1 < len(args):
            input_path = args[idx + 1]
            idx += 2
        elif arg in {"-o", "--output"} and idx + 1 < len(args):
            output_path = args[idx + 1]
            idx += 2
        elif arg == "--wait":
            wait = True
            idx += 1
        elif arg == "--png":
            png_sequence = True
            idx += 1
        elif arg in {"--cpu", "--gpu"}:
            if force_backend is not None:
                raise CliUsageError("Cannot specify both --cpu and --gpu")
            force_backend = arg.lstrip("-").lower()
            idx += 1
        elif arg.startswith("-"):
            raise CliUsageError(
                f"Unknown flag: {arg}. "
                "Usage: render -i <input.psd> [-o <output.mp4>] [--cpu|--gpu] [--wait] [--png]"
            )
        else:
            if input_path is None:
                input_path = arg
            else:
                raise CliUsageError(
                    f"Extra positional: {arg}. Usage: render -i <input.psd> [-o <output.mp4>] [--cpu|--gpu]"
                )
            idx += 1

    if input_path is None:
        raise CliUsageError(
            "Usage: render -i <input.psd> [-o <output.mp4>] [--cpu|--gpu] [--wait] [--png]"
        )

    validated_input = _require_file(input_path)
    if not validated_input.lower().endswith(".psd"):
        raise CliUsageError(
            f"Input must be a .psd file, got: {validated_input}"
        )

    orchestrator = _system_container(config_path).orchestrator
    return SystemCommand(orchestrator).run_start(
        validated_input,
        output_path,
        wait=wait,
        png_sequence=png_sequence,
        raster_backend=force_backend,
    )


# =============================================================================
# 2. JOB (list / status / cancel)
# =============================================================================


def _cmd_job(args: list[str]) -> int:
    """Dispatch job subcommands: list, status, cancel."""
    config_path = _take_config_path(args)
    if not args:
        raise CliUsageError("Usage: job <list|status|cancel> [--id <run-id>]")

    subcommand = args[0]
    command = SystemCommand(_system_container(config_path).orchestrator)

    if subcommand == "list":
        return command.run_job_list()
    if subcommand == "status":
        run_id = _extract_id(args[1:])
        if run_id is None:
            raise CliUsageError("Usage: job status --id <run-id>")
        return command.run_status(run_id)
    if subcommand == "cancel":
        run_id = _extract_id(args[1:])
        if run_id is None:
            raise CliUsageError("Usage: job cancel --id <run-id>")
        return command.run_cancel(run_id)
    raise UnknownCommandError(f"job {subcommand}")


def _extract_id(args: list[str]) -> str | None:
    """Extract --id value from a flag list."""
    for i, arg in enumerate(args):
        if arg in {"--id"} and i + 1 < len(args):
            return args[i + 1]
        if arg.startswith("--id="):
            return arg.partition("=")[2]
    return None


# =============================================================================
# 3. DEBUG (Visual Debugging & Audits)
# =============================================================================


def build_debug_command() -> DebugCommand:
    """Compose the debug command from the standalone debug member container."""
    from modules.cli.src.surface_cli_debug_command import DebugCommand
    from modules.debug.src.root_debug_container import DebugContainer

    container = DebugContainer()
    return DebugCommand(container.orchestrator)


def _debug_inspect(debug_cmd: DebugCommand, subargs: list[str]) -> int:
    """Run safe-area inspection audit output for a PSD file."""
    if not subargs:
        raise CliUsageError("Usage: debug inspect <file.psd> [-j|--json]")
    file_path = _require_file(subargs[0])
    as_json = "-j" in subargs or "--json" in subargs
    return debug_cmd.run_inspect(PsdFilePathVO(value=file_path), as_json=as_json)


def _debug_ui(debug_cmd: DebugCommand, subargs: list[str]) -> int:
    """Render Photoshop UI shell debug frames for a PSD file."""
    if not subargs:
        raise CliUsageError(
            "Usage: debug ui <file.psd> [-f|--frame index] [-o|--output path]"
        )
    file_path = _require_file(subargs[0])
    frame_idx = 0
    output_path: Path | None = None
    i = 1
    while i < len(subargs):
        if subargs[i] in {"-f", "--frame"} and i + 1 < len(subargs):
            frame_idx = int(subargs[i + 1])
            i += 2
        elif subargs[i] in {"-o", "--output"} and i + 1 < len(subargs):
            output_path = Path(subargs[i + 1])
            i += 2
        else:
            raise CliUsageError(
                f"Unknown argument: {subargs[i]}. "
                "Usage: debug ui <file.psd> [-f|--frame index] [-o|--output path]"
            )
    return debug_cmd.run_ui(
        PsdFilePathVO(value=file_path), frame_index=frame_idx, output_path=output_path
    )


def _debug_mockup(debug_cmd: DebugCommand, subargs: list[str]) -> int:
    """Render design mockup debug frames with optional contact sheet."""
    if not subargs:
        raise CliUsageError(
            "Usage: debug mockup <file.psd> [-f|--frame index]"
            " [-o|--output-dir dir] [--contact-sheet]"
        )
    file_path = _require_file(subargs[0])
    frame_index: int | None = None
    out_dir: Path | None = None
    contact_sheet = False
    i = 1
    while i < len(subargs):
        if subargs[i] in {"-f", "--frame"} and i + 1 < len(subargs):
            frame_index = int(subargs[i + 1])
            i += 2
        elif subargs[i] in {"-o", "--output-dir", "--output"} and i + 1 < len(subargs):
            out_dir = Path(subargs[i + 1])
            i += 2
        elif subargs[i] == "--contact-sheet":
            contact_sheet = True
            i += 1
        else:
            raise CliUsageError(
                f"Unknown argument: {subargs[i]}. "
                "Usage: debug mockup <file.psd> [-f|--frame index] "
                "[-o|--output-dir dir] [--contact-sheet]"
            )
    return debug_cmd.run_mockup(
        PsdFilePathVO(value=file_path),
        frame_index=frame_index,
        output_dir=out_dir,
        contact_sheet=contact_sheet,
    )


def _debug_cursor(debug_cmd: DebugCommand, subargs: list[str]) -> int:
    """Render isolated cursor overlay debug frames for a PSD file."""
    if not subargs:
        raise CliUsageError(
            "Usage: debug cursor <file.psd> [-f|--frame index] [-o|--output-dir dir]"
        )
    file_path = _require_file(subargs[0])
    frame_index: int | None = None
    out_dir: Path | None = None
    i = 1
    while i < len(subargs):
        if subargs[i] in {"-f", "--frame"} and i + 1 < len(subargs):
            frame_index = int(subargs[i + 1])
            i += 2
        elif subargs[i] in {"-o", "--output-dir", "--output"} and i + 1 < len(subargs):
            out_dir = Path(subargs[i + 1])
            i += 2
        else:
            raise CliUsageError(
                f"Unknown argument: {subargs[i]}. "
                "Usage: debug cursor <file.psd> [-f|--frame index] [-o|--output-dir dir]"
            )
    return debug_cmd.run_cursor(
        PsdFilePathVO(value=file_path), frame_index=frame_index, output_dir=out_dir
    )


_DEBUG_SUBCOMMAND_RUNNERS: dict[str, Callable[[DebugCommand, list[str]], int]] = {
    "inspect": _debug_inspect,
    "ui": _debug_ui,
    "mockup": _debug_mockup,
    "cursor": _debug_cursor,
}


def _cmd_debug(args: list[str]) -> int:
    """Dispatch visual debugging and safe-area auditing."""
    if not args:
        raise CliUsageError(
            "Usage: debug <mockup|ui|cursor|inspect> <file.psd> [options]"
        )

    subcommand = args[0]
    runner = _DEBUG_SUBCOMMAND_RUNNERS.get(subcommand)
    if runner is None:
        raise UnknownCommandError(f"debug {subcommand}")
    debug_cmd = build_debug_command()
    return runner(debug_cmd, args[1:])


# =============================================================================
# 3b. SCRIPTING (diagnostics & manifest generation)
# =============================================================================


def _cmd_scripting(args: list[str]) -> int:
    """Dispatch Scripting diagnostics: parse, validate, classify, run-pipeline."""
    if not args:
        raise CliUsageError(
            "Usage: scripting <parse|validate|classify|run-pipeline> <file.psd>"
        )

    subcommand = args[0]
    if subcommand not in {"parse", "validate", "classify", "run-pipeline"}:
        raise UnknownCommandError(f"scripting {subcommand}")
    if len(args) < 2:
        raise CliUsageError(f"Usage: scripting {subcommand} <file.psd>")

    remaining = list(args[1:])
    _take_config_path(remaining)
    file_path = _require_file(remaining[0])
    if not file_path.lower().endswith(".psd"):
        raise CliUsageError(f"Input must be a .psd file, got: {file_path}")

    scripting = ScriptingCommand(ScriptingContainer().orchestrator)
    psd_vo = PsdFilePathVO(value=file_path)

    if subcommand == "parse":
        return scripting.run_parse(psd_vo)
    if subcommand == "validate":
        return scripting.run_validate(psd_vo)
    if subcommand == "classify":
        return scripting.run_classify(psd_vo)
    # run-pipeline
    return scripting.run_pipeline(psd_vo)


# =============================================================================
# 3c. ANIMATOR (manifest diagnostics)
# =============================================================================


def _cmd_animator(args: list[str]) -> int:
    """Generate an Animator manifest from a PSD or an existing Scripting manifest."""
    if not args:
        raise CliUsageError("Usage: animator <file.psd | manifest.json>")

    remaining = list(args)
    _take_config_path(remaining)
    file_path = _require_file(remaining[0])

    animator = AnimatorCommand(AnimatorContainer().orchestrator)

    # If the file is a .json manifest, run the Animator pipeline directly
    if file_path.lower().endswith(".json"):
        return animator.run_pipeline(FilePath(value=file_path))

    # Otherwise treat as a PSD: run scripting pipeline then animator
    if not file_path.lower().endswith(".psd"):
        raise CliUsageError(f"Input must be a .psd or .json file, got: {file_path}")

    return animator.run_psd_pipeline(
        PsdFilePathVO(value=file_path), ScriptingContainer().orchestrator
    )


# =============================================================================
# 4. ACCOUNT (backend-only user management)
# =============================================================================


def _cmd_account(args: list[str]) -> int:
    """Manage PSD Timelapse user accounts (backend-operator only)."""
    from modules.shared.src.utility_common_account import (
        create_account,
        delete_account,
        list_usernames,
    )

    if not args:
        raise CliUsageError("Usage: account <create|list|delete> [username]")
    sub = args[0]
    if sub == "list":
        for name in list_usernames():
            print(name)
        return 0
    if sub == "create":
        if len(args) < 2:
            raise CliUsageError("Usage: account create <username>")
        username = args[1]
        password = os.environ.get("PSD_ACCOUNT_PASSWORD")
        if password is None:
            import getpass

            password = getpass.getpass("Password: ")
        create_account(username, password)
        print(f"Created account: {username}")
        return 0
    if sub == "delete":
        if len(args) < 2:
            raise CliUsageError("Usage: account delete <username>")
        username = args[1]
        if not delete_account(username):
            raise CliUsageError(f"Account not found: {username}")
        print(f"Deleted account: {username}")
        return 0
    raise UnknownCommandError(f"account {sub}")


# =============================================================================
# 5. INIT
# =============================================================================


def _cmd_init(args: list[str]) -> int:
    """Initialize local .psdtimelapse workspace direct symlink to XDG data."""
    if len(args) > 1:
        raise CliUsageError("Usage: init [target-dir]")
    target_dir = args[0] if args else None
    return SystemCommand(_system_container(None).orchestrator).run_init(target_dir)


# =============================================================================
# 6. STUDIO (interactive)
# =============================================================================


def build_studio() -> InteractiveStudio:
    """Compose the interactive studio from feature containers."""
    scripting_orchestrator = ScriptingContainer().orchestrator
    return InteractiveStudio(
        scripting_command=ScriptingCommand(scripting_orchestrator),
        animator_command=AnimatorCommand(AnimatorContainer().orchestrator),
        system_command=SystemCommand(_system_container(None).orchestrator),
        scripting_orchestrator=scripting_orchestrator,
    )


def run_studio() -> int:
    """Run the interactive loop until the user exits."""
    studio = build_studio()
    print(" Type a number or its letter to choose. Press Ctrl+C to cancel a render.\n")
    while True:
        try:
            choice = studio.render_menu()
            result = studio.run_once(choice)
        except StopIteration:
            break
        if result is None:
            print("Goodbye!")
            break
    return 0


# =============================================================================
# DISPATCH & MAIN ENTRY
# =============================================================================


def _cli_handlers() -> dict[str, Callable[[list[str]], int]]:
    """Build the top-level command map; resolved at call time."""
    return {
        "render": _cmd_render,
        "job": _cmd_job,
        "debug": _cmd_debug,
        "scripting": _cmd_scripting,
        "animator": _cmd_animator,
        "account": _cmd_account,
        "init": _cmd_init,
        "studio": lambda _args: run_studio(),
    }


def _dispatch(args: list[str]) -> int:
    if args and args[0] in _HELP_FLAGS:
        print(USAGE)
        return 0
    if not args:
        return run_studio()
    handler = _cli_handlers().get(args[0])
    if handler is not None:
        return handler(args[1:])
    raise UnknownCommandError(args[0])


def _report_failure(
    exc: BaseException,
    prose: str,
    exit_code: int,
    diagnostics: DiagnosticsCommand,
    json_mode: bool,
) -> int:
    """Emit one failure as the JSON envelope when JSON was asked for, else as prose."""
    if json_mode:
        diagnostics.print_error_envelope(exc)
    else:
        print(prose)
    return exit_code


def main(argv: Sequence[str] | None = None) -> int:
    """Run the local CLI and return a process-compatible status code."""
    app_logger()
    _install_signal_handlers()
    request_token = bind_request_id(os.environ.get(REQUEST_ID_ENV_VAR, ""))
    args = list(sys.argv[1:] if argv is None else argv)
    diagnostics = DiagnosticsCommand()
    json_mode = diagnostics.json_mode_requested(args)
    try:
        return _dispatch(args)
    except KeyboardInterrupt:
        _LOGGER.warning("interrupted: active render cancelled")
        return _report_failure(
            CliExecutionError("interrupted: active render cancelled"),
            "Interrupted: active render cancelled.",
            130,
            diagnostics,
            json_mode,
        )
    except UnknownCommandError as exc:
        _LOGGER.warning("unknown-command: %s", exc)
        return _report_failure(exc, f"Error: {exc}", 2, diagnostics, json_mode)
    except CliUsageError as exc:
        _LOGGER.warning("usage-error: %s", exc)
        return _report_failure(exc, f"Error: {exc}", 2, diagnostics, json_mode)
    except FileNotFoundError as exc:
        _LOGGER.warning("missing-file: %s", exc)
        return _report_failure(
            exc, f"Error: missing-file - {exc}", 2, diagnostics, json_mode
        )
    except PsdValidationError as exc:
        _LOGGER.error("validation-failed: %s", exc)
        return _report_failure(
            exc, f"Error: validation-failed - {exc}", 2, diagnostics, json_mode
        )
    except (
        CliError,
        AnimatorError,
        CompositorError,
        RendererError,
        PipelineStateError,
        KeyError,
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
    ) as exc:
        _LOGGER.error("execution-failed: %s", exc, exc_info=exc)
        return _report_failure(
            exc, f"Error: execution-failed - {exc}", 1, diagnostics, json_mode
        )
    finally:
        reset_request_id(request_token)


if __name__ == "__main__":
    raise SystemExit(main())
