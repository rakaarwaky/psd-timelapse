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
from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_diagnostics_command import DiagnosticsCommand
from modules.cli.src.surface_cli_interactive_command import InteractiveStudio
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_error import (
    CommonDomainError,
    ConfigurationError,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.common.utility_common_request_context import (
    REQUEST_ID_ENV_VAR,
    bind_request_id,
    reset_request_id,
)
from modules.shared.src.taxonomy_animator_error import AnimatorError
from modules.shared.src.taxonomy_cli_error import (
    CliError,
    CliExecutionError,
    CliMissingFileError,
    CliUsageError,
    UnknownCommandError,
)
from modules.shared.src.taxonomy_compositor_error import CompositorError
from modules.shared.src.taxonomy_renderer_error import RendererError
from modules.shared.src.taxonomy_scripting_error import PsdValidationError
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
  render <file.psd> [-o path]
                                          Render a PSD to timelapse MP4
                                          (overlay/color_burn layers use a
                                          per-frame CPU composite on the GPU
                                          path; set PSD_RASTER_BACKEND=cpu for
                                          a pure-CPU rasterizer)
  inspect <file.psd> [-l] [-c] [-g] [-j]
                                         Inspect PSD layers, classification, and geometry
  manifest <file.psd> [-s stage] [-o path]
                                         Generate Scripting and Animator manifests
  debug <mockup|ui|cursor|inspect> <file.psd> [options]
                                         Render visual debugging frames and safe-area audits
  job <status|progress|cancel|result|retry|config> [run-id]
                                         Manage background render jobs and system config
  init [target-dir]                      Initialize .psdtimelapse direct symlink to XDG data
  account <create|list|delete> [username]
                                         Manage user accounts (backend-only)

Flags:
  -o, --output <path>                    Output destination path
  -l, --layers                           Show ordered layer names
  -c, --classify                         Show layer reveal classification
  -g, --geometry                         Show 2.5D coordinate space metrics
  -j, --json                             Output results formatted as JSON
  -s, --stage <all|scripting|animator>   Manifest generation stage (default: all)
  -f, --frame <int>                      Target frame index for debug frame render
      --config <path>                    JSON render configuration (default: auto-discover)
      --contact-sheet                    Generate contact sheet for debug frames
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


def _system_container(config_path: FilePath | None) -> SystemContainer:
    """Compose the system container, reporting configuration faults as usage errors."""
    global _ACTIVE_ORCHESTRATOR
    try:
        container = SystemContainer(config_path=config_path)
        # The pipeline is now wired lazily (WP-06 6.9), so construction no longer
        # reads the config. Load it here so a locked-field fault surfaces as a
        # usage error at the CLI boundary instead of being wrapped in
        # SystemControllerError by the orchestrator and leaving as exit 1.
        container.configuration.load()
    except ConfigurationError as error:
        raise CliUsageError(str(error)) from error
    _ACTIVE_ORCHESTRATOR = container
    return container


def _print_json(value: object) -> None:
    """Print JSON diagnostics with deterministic indentation."""
    print(json.dumps(value, indent=2, default=str))


# =============================================================================
# 1. RENDER (Unified Pipeline Execution)
# =============================================================================


def _cmd_render(args: list[str]) -> int:
    """Render a PSD to timelapse MP4 using the sequential System controller."""
    if not args:
        raise CliUsageError("Usage: render <file.psd> [-o|--output path]")

    config_path = _take_config_path(args)
    input_path: str | None = None
    output_path: str | None = None

    idx = 0
    while idx < len(args):
        arg = args[idx]
        if arg in {"-o", "--output"} and idx + 1 < len(args):
            output_path = args[idx + 1]
            idx += 2
        elif arg.startswith("-"):
            raise CliUsageError(f"Unknown flag: {arg}")
        else:
            if input_path is None:
                input_path = _require_file(arg)
            else:
                raise CliUsageError(
                    f"Extra positional: {arg}. Usage: render <file.psd> [-o|--output path]"
                )
            idx += 1

    if input_path is None:
        raise CliUsageError("Usage: render <file.psd> [-o|--output path]")

    return SystemCommand(_system_container(config_path).orchestrator).run_render(
        input_path, output_path
    )


# =============================================================================
# 2. INSPECT (PSD Analysis & Diagnostics)
# =============================================================================


def _cmd_inspect(args: list[str]) -> int:
    """Inspect PSD dimensions, layer hierarchy, classification, and geometry."""
    if not args:
        raise CliUsageError(
            "Usage: inspect <file.psd> [-l|--layers] [-c|--classify] [-g|--geometry] [-j|--json]"
        )

    file_path: str | None = None
    show_layers = False
    show_classify = False
    show_geometry = False
    as_json = False

    idx = 0
    while idx < len(args):
        arg = args[idx]
        if arg in {"-l", "--layers"}:
            show_layers = True
        elif arg in {"-c", "--classify"}:
            show_classify = True
        elif arg in {"-g", "--geometry"}:
            show_geometry = True
        elif arg in {"-j", "--json"}:
            as_json = True
        elif arg.startswith("-"):
            raise CliUsageError(f"Unknown flag: {arg}")
        else:
            if file_path is None:
                file_path = _require_file(arg)
            else:
                raise CliUsageError(
                    f"Extra positional: {arg}. Usage: inspect <file.psd> "
                    "[-l|--layers] [-c|--classify] [-g|--geometry] [-j|--json]"
                )
            idx += 1
            continue
        idx += 1

    if file_path is None:
        raise CliUsageError(
            "Usage: inspect <file.psd> [-l|--layers] [-c|--classify] [-g|--geometry] [-j|--json]"
        )

    scripting_orch = ScriptingContainer().orchestrator
    psd_vo = PsdFilePathVO(value=file_path)

    if as_json:
        info = scripting_orch.validate_psd(psd_vo)
        layers = scripting_orch.parse_psd(psd_vo)
        classifications = scripting_orch.classify_layers(layers)
        data: dict[str, object] = {
            "file": file_path,
            "canvas": {"width": info.width, "height": info.height},
            "layers_count": {
                "top_level": info.top_level_count,
                "total": info.layer_count,
            },
        }
        if show_layers or not (show_classify or show_geometry):
            data["layers"] = [
                {"index": i, "name": layer.display_name}
                for i, layer in enumerate(layers, start=1)
            ]
        if show_classify or not (show_layers or show_geometry):
            data["classifications"] = [
                {
                    "name": layer.display_name,
                    "category": c.category,
                    "reveal_style": c.reveal_style.value,
                    "reason": c.reason,
                }
                for layer, c in zip(layers, classifications, strict=False)
            ]
        _print_json(data)
        return 0

    command = ScriptingCommand(scripting_orch)
    if not (show_layers or show_classify or show_geometry):
        command.run_validate(psd_vo)
        command.run_classify(psd_vo)
        return 0

    if show_layers:
        command.run_parse(psd_vo)
    if show_classify:
        command.run_classify(psd_vo)
    if show_geometry:
        debug_cmd = build_debug_command()
        debug_cmd.run_inspect(psd_vo, as_json=False)

    return 0


# =============================================================================
# 3. MANIFEST (Scripting & Animator Manifest Export)
# =============================================================================


def _cmd_manifest(args: list[str]) -> int:
    """Generate Scripting or Animator manifest JSON files."""
    if not args:
        raise CliUsageError(
            "Usage: manifest <file.psd> [-s|--stage all|scripting|animator] [-o|--output path]"
        )

    file_path: str | None = None
    stage = "all"
    output_path: str | None = None

    idx = 0
    while idx < len(args):
        arg = args[idx]
        if arg in {"-s", "--stage"} and idx + 1 < len(args):
            stage = args[idx + 1].lower()
            idx += 2
        elif arg in {"-o", "--output"} and idx + 1 < len(args):
            output_path = args[idx + 1]
            idx += 2
        elif arg.startswith("-"):
            raise CliUsageError(f"Unknown flag: {arg}")
        else:
            if file_path is None:
                file_path = _require_file(arg)
            else:
                raise CliUsageError(
                    f"Extra positional: {arg}. Usage: manifest <file.psd> "
                    "[-s|--stage all|scripting|animator] [-o|--output path]"
                )
            idx += 1
            continue

    if file_path is None:
        raise CliUsageError(
            "Usage: manifest <file.psd> [-s|--stage all|scripting|animator] [-o|--output path]"
        )

    scripting_orch = ScriptingContainer().orchestrator
    animator_orch = AnimatorContainer().orchestrator

    if Path(file_path).suffix.lower() == ".json":
        out_vo_file = FilePath(value=output_path) if output_path else None
        return AnimatorCommand(animator_orch).run_pipeline(
            FilePath(value=file_path), output_path=out_vo_file
        )

    psd_vo = PsdFilePathVO(value=file_path)

    if stage == "scripting":
        out_vo = ManifestPathVO(value=output_path) if output_path else None
        return ScriptingCommand(scripting_orch).run_pipeline(psd_vo, output_path=out_vo)

    if stage == "animator":
        out_vo_file = FilePath(value=output_path) if output_path else None
        return AnimatorCommand(animator_orch).run_psd_pipeline(
            psd_vo, scripting=scripting_orch, animator_output=out_vo_file
        )

    if stage == "all":
        script_out = (
            ManifestPathVO(
                value=str(
                    Path(output_path).with_name(
                        f"scripting-{Path(file_path).stem}.json"
                    )
                )
            )
            if output_path
            else None
        )
        anim_out = (
            FilePath(
                value=str(
                    Path(output_path).with_name(f"animator-{Path(file_path).stem}.json")
                )
            )
            if output_path
            else None
        )
        ScriptingCommand(scripting_orch).run_pipeline(psd_vo, output_path=script_out)
        AnimatorCommand(animator_orch).run_psd_pipeline(
            psd_vo,
            scripting=scripting_orch,
            manifest_output=script_out,
            animator_output=anim_out,
        )
        return 0

    raise CliUsageError(
        f"Invalid stage: {stage}. Must be 'all', 'scripting', or 'animator'."
    )


# =============================================================================
# 4. DEBUG (Visual Debugging & Audits)
# =============================================================================


def build_debug_command() -> DebugCommand:
    """Compose the debug command from the compositor debug aggregate."""
    from modules.cli.src.surface_cli_debug_command import DebugCommand
    from modules.compositor.src.root_compositor_container import (
        CompositorContainer,
    )

    compositor = CompositorContainer()
    return DebugCommand(compositor.debug_aggregate)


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
# 5. JOB (Background Job & System State Management)
# =============================================================================

_JOB_UNARY_RUNNERS: dict[str, Callable[[SystemCommand, str | None], int]] = {
    "progress": SystemCommand.run_progress,
    "cancel": SystemCommand.run_cancel,
    "result": SystemCommand.run_result,
    "retry": SystemCommand.run_retry,
}


def _cmd_job(args: list[str]) -> int:
    """Dispatch Job and controller operations."""
    config_path = _take_config_path(args)
    if not args:
        raise CliUsageError(
            "Usage: job <status|progress|cancel|result|retry|config> [run-id]"
        )

    subcommand = args[0]
    command = SystemCommand(_system_container(config_path).orchestrator)

    if subcommand == "status":
        return command.run_status()
    if subcommand == "config":
        return command.run_config()

    runner = _JOB_UNARY_RUNNERS.get(subcommand)
    if runner is not None:
        job_id = args[1] if len(args) > 1 else None
        return runner(command, job_id)

    raise UnknownCommandError(f"job {subcommand}")


# =============================================================================
# 6. INIT & STUDIO
# =============================================================================


def _cmd_init(args: list[str]) -> int:
    """Initialize local .psdtimelapse workspace direct symlink to XDG data."""
    if len(args) > 1:
        raise CliUsageError("Usage: init [target-dir]")
    target_dir = args[0] if args else None
    return SystemCommand(_system_container(None).orchestrator).run_init(target_dir)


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
# ACCOUNT (backend-only user management)
# =============================================================================


def _cmd_account(args: list[str]) -> int:
    """Manage PSD Timelapse user accounts (backend-operator only)."""
    from modules.shared.src.common.utility_common_account import (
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


"""
USAGE_PLACEHOLDER = None
"""

_JSON_FLAGS = frozenset({"-j", "--json"})


def _warn_alias_ignores_json(argv: list[str]) -> None:
    """Tell the user a legacy alias prints prose on success even with -j (CLI-02).

    The alias still honours ``-j`` on the failure path, because JSON mode is read
    from raw argv in ``main``. This notice only makes the success-path deviation
    visible on stderr; stdout stays prose so existing consumers do not regress.
    """
    if any(argument in _JSON_FLAGS for argument in argv):
        print(
            "note: this legacy alias prints human-readable output on success; "
            "-j/--json is honoured only on failure. Use 'inspect' or 'manifest' "
            "for machine-readable success output.",
            file=sys.stderr,
        )


def _cmd_system_compat(args: list[str]) -> int:
    if not args:
        raise CliUsageError(
            "Usage: system <run|status|progress|cancel|result|retry|config> [args]"
        )
    if args[0] == "run":
        return _cmd_render(args[1:])
    return _cmd_job(args)


def _cmd_scripting_compat(args: list[str]) -> int:
    if not args:
        raise CliUsageError(
            "Usage: scripting <parse|classify|validate|run-pipeline> <file.psd>"
        )
    sub = args[0]
    if sub in {"parse", "validate", "classify", "run-pipeline"} and len(args) < 2:
        raise CliUsageError(
            "Usage: scripting <parse|classify|validate|run-pipeline> <file.psd>"
        )
    _warn_alias_ignores_json(args)
    if sub in {"parse", "validate", "classify"}:
        flag = {"parse": "-l", "classify": "-c", "validate": ""}[sub]
        cmd_args = [args[1]] + ([flag] if flag else [])
        return _cmd_inspect(cmd_args)
    if sub == "run-pipeline":
        return _cmd_manifest([args[1], "--stage", "scripting"])
    raise UnknownCommandError(f"scripting {sub}")


def _cmd_animator_compat(args: list[str]) -> int:
    if len(args) != 1:
        raise CliUsageError("Usage: animator <file.psd>")
    _warn_alias_ignores_json(args)
    return _cmd_manifest([args[0], "--stage", "animator"])


def _cmd_compositor_compat(args: list[str]) -> int:
    if len(args) != 1 or args[0] != "compose":
        raise CliUsageError("Usage: compositor compose <file.psd> [--output path]")
    return _cmd_render(args[1:])


# =============================================================================
# DISPATCH & MAIN ENTRY
# =============================================================================


def _cli_handlers() -> dict[str, Callable[[list[str]], int]]:
    """Build the top-level command map; resolved at call time."""
    return {
        "render": _cmd_render,
        "inspect": _cmd_inspect,
        "manifest": _cmd_manifest,
        "debug": _cmd_debug,
        "job": _cmd_job,
        "init": _cmd_init,
        "studio": lambda _args: run_studio(),
        "account": _cmd_account,
        # Backward compatibility aliases
        "system": _cmd_system_compat,
        "scripting": _cmd_scripting_compat,
        "animator": _cmd_animator_compat,
        "compositor": _cmd_compositor_compat,
    }


def _dispatch(args: list[str]) -> int:
    if args and args[0] in _HELP_FLAGS:
        print(USAGE)
        return 0
    if not args:
        # No arguments -> launch the interactive studio (guided mode).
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
    # Open the rotating app log first: every failure path below, the signal
    # handler, and anything the commands log, writes through that one logger
    # (merged-plan X-A1 moved this out of the logger's construction).
    app_logger()
    _install_signal_handlers()
    # One correlation id per command run: the app log, the per-run evidence
    # records, and any error envelope quote the same value (O-01). The binding
    # is released on the way out, so a caller that runs the CLI in-process (an
    # embedding host, a test) does not inherit this command's identifier.
    request_token = bind_request_id(os.environ.get(REQUEST_ID_ENV_VAR, ""))
    args = list(sys.argv[1:] if argv is None else argv)
    diagnostics = DiagnosticsCommand()
    json_mode = diagnostics.json_mode_requested(args)
    try:
        return _dispatch(args)
    except KeyboardInterrupt:
        # The signal handler already asked the run to stop; the orchestrator
        # records CANCELLED and flushes evidence, so the CLI only reports the
        # interruption and leaves with the shell convention for SIGINT (R-01).
        # JSON mode keeps the FR-004 contract: one envelope, exit 130.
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
