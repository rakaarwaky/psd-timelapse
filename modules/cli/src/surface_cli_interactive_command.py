"""Interactive terminal studio for PSD Timelapse (English UI).

A guided menu so users never have to memorize CLI commands or ``--`` flags.
Every top-level non-interactive command (``render``, ``job``, ``debug``,
``scripting``, ``animator``, ``account``, ``init``, ``help``) is represented
here with interactive option pickers for its subcommands and ``--`` flags.
All collaborators are injected by the root entrypoint (no root-layer imports
here, keeping the dependency direction one-way).
"""

from __future__ import annotations

import getpass
import glob
import importlib.util
import os
import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
)

from modules.animator.src.taxonomy_animator_error import AnimatorError
from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_debug_command import DebugCommand
from modules.cli.src.surface_cli_diagnostics_command import DiagnosticsCommand
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.cli.src.taxonomy_cli_error import CliError, CliExecutionError
from modules.cli.src.taxonomy_cli_vo import CliErrorCode
from modules.compositor.src.taxonomy_compositor_error import CompositorError
from modules.renderer.src.taxonomy_renderer_error import RendererError
from modules.scripting.src.contract_scripting_aggregate import ScriptingAggregate
from modules.scripting.src.taxonomy_scripting_error import PsdValidationError
from modules.shared.src.taxonomy_common_error import CommonDomainError
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.utility_common_account import (
    create_account,
    delete_account,
    list_usernames,
)
from modules.system.src.taxonomy_system_error import SystemErrorCode
from modules.system.src.taxonomy_system_vo import ProgressSnapshotVO

#: Tab completion is provided by the optional ``readline`` module, absent on bare
#: Windows. Probing with find_spec keeps the import itself type-checked where it
#: runs and skipped where it does not.
_HAS_READLINE = importlib.util.find_spec("readline") is not None

_BANNER_TITLE = "PSD Timelapse Interactive"
_BANNER_NARROW_COLS = 40
_BANNER_MAX_COLS = 60
_CANCEL_WORDS = frozenset({"q", "quit", "cancel", "back"})

#: One remediation line per error class the studio can surface (6.3), keyed on
#: the taxonomy enum values DiagnosticsCommand resolves. Unknown codes fall
#: back to the message alone, so nothing is silently dropped.
_REMEDIATION_HINTS: dict[CliErrorCode | SystemErrorCode, str] = {
    CliErrorCode.MISSING_FILE: "Check the path; it is shown exactly as the CLI received it.",
    CliErrorCode.USAGE_ERROR: "Run the command with --help to see the accepted arguments.",
    CliErrorCode.EXECUTION_FAILED: "Re-run with -j for the machine-readable envelope, or inspect the log.",
    SystemErrorCode.ACTIVE_JOB_CONFLICT: "A render is already running; cancel it first via job -> cancel.",
}


def _render_banner(cols: int) -> str:
    """Build the studio banner sized to the terminal, collapsing when very narrow.

    The caller derives ``cols`` from the console width so the rule never
    overflows or leaves a ragged edge on a resized window (6.10); below
    :data:`_BANNER_NARROW_COLS` the box cannot hold its frame, so it becomes a
    single line rather than wrapping mid-title.
    """
    if cols < _BANNER_NARROW_COLS:
        return f"== {_BANNER_TITLE} =="
    width = min(cols, _BANNER_MAX_COLS)
    rule = "=" * width
    return f"{rule}\n {_BANNER_TITLE}\n{rule}"


def _path_matches(text: str) -> list[str]:
    """Return completion candidates for a partial path, favouring ``*.psd`` files.

    Directories and ``.psd`` files always complete; any other file completes only
    once the user has begun an explicit filename (typed a dot), so a bare tab
    lists the browsable subset instead of flooding the terminal (6.5).
    """
    directory = os.path.dirname(text)
    prefix = os.path.basename(text)
    search_dir = directory or "."
    want_any_file = bool(prefix)
    matches: list[str] = []
    for entry in sorted(glob.glob(os.path.join(glob.escape(search_dir), prefix + "*"))):
        if os.path.isdir(entry):
            matches.append(os.path.join(entry, ""))
        elif want_any_file or entry.lower().endswith(".psd"):
            matches.append(entry)
    return matches


def _complete_path(text: str, state: int) -> str | None:
    """Readline completer callback returning the ``state``-th path match."""
    matches = _path_matches(text)
    return matches[state] if state < len(matches) else None


def _prompt(message: str) -> str:
    if _HAS_READLINE:
        import readline

        readline.set_completer(_complete_path)
        readline.set_completer_delims(" \t\n")
        readline.parse_and_bind("tab: complete")
    try:
        return input(message).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise StopIteration from None


@dataclass
class SessionState:
    """The mutable session the studio view reads and the dispatcher mutates (6.11).

    Presentation code never owns state; the current PSD lives here so the
    studio stays a view-and-dispatch layer and the prompt helpers take and
    return data instead of reaching into the menu.
    """

    current_psd: PsdFilePathVO | None = None


def _ask_file_path(
    console: Console,
    label: str,
    allowed_suffixes: tuple[str, ...],
) -> FilePath | None:
    """Loop until an existing file with an accepted extension is given, or cancelled."""
    ext_list = " or ".join(allowed_suffixes)
    while True:
        raw = _prompt(f"Enter {label} path (or 'q' to go back): ")
        if raw.lower() in _CANCEL_WORDS:
            return None
        if not raw:
            console.print(f"  [red]! Please enter a {ext_list} file path.[/red]")
            continue
        candidate = Path(raw).expanduser()
        if not candidate.is_file():
            console.print(f"  [red]! File not found:[/red] {candidate}")
            continue
        if candidate.suffix.lower() not in allowed_suffixes:
            console.print(
                f"  [red]! Unsupported extension '{candidate.suffix}'[/red]"
                f": only {ext_list} is accepted"
            )
            continue
        return FilePath(value=str(candidate.resolve()))


def _ask_psd_path(console: Console) -> PsdFilePathVO | None:
    """Loop until an existing .psd file is given, or the user cancels."""
    chosen = _ask_file_path(console, "PSD file", (".psd",))
    return None if chosen is None else PsdFilePathVO(value=chosen.value)


def _ask_optional_output(
    console: Console, label: str = "Output path"
) -> FilePath | None:
    while True:
        raw = _prompt(
            f"{label} (press Enter for automatic per-PSD location): "
        )
        if not raw or raw.lower() in _CANCEL_WORDS:
            console.print("  [dim]i Output: automatic per-PSD XDG layout[/dim]")
            return None
        resolved = Path(raw).expanduser().resolve()
        if resolved.is_dir():
            console.print(
                f"  [red]! '{label}' is a directory, not a file.[/red] "
                f"Enter a file path, or 'q' to fall back to the automatic XDG layout."
            )
            continue
        console.print(f"  [green]→ {label}:[/green] {resolved}")
        return FilePath(value=str(resolved))


def _ask_optional_dir(console: Console, label: str) -> Path | None:
    raw = _prompt(f"{label} (press Enter for default): ")
    if not raw or raw.lower() in _CANCEL_WORDS:
        return None
    resolved = Path(raw).expanduser().resolve()
    console.print(f"  [green]→ {label}:[/green] {resolved}")
    return resolved


def _ask_optional_config(console: Console) -> FilePath | None:
    while True:
        raw = _prompt("Config JSON path (--config, press Enter for auto-discover): ")
        if not raw or raw.lower() in _CANCEL_WORDS:
            return None
        candidate = Path(raw).expanduser().resolve()
        if not candidate.is_file():
            console.print(f"  [red]! Config file not found:[/red] {candidate}")
            continue
        console.print(f"  [green]→ Config:[/green] {candidate}")
        return FilePath(value=str(candidate))


def _ask_optional_int(console: Console, label: str) -> int | None:
    while True:
        raw = _prompt(f"{label} (press Enter for default): ")
        if not raw or raw.lower() in _CANCEL_WORDS:
            return None
        try:
            return int(raw)
        except ValueError:
            console.print(f"  [red]! Invalid integer:[/red] {raw}")


def _choose_option[T](
    console: Console,
    heading: str,
    options: Sequence[tuple[str, str, T]],
    *,
    default_index: int | None = 0,
) -> tuple[bool, T | None]:
    """Present numbered flag/subcommand choices so users never memorize flags.

    Returns ``(False, None)`` when the user cancels with ``q``/``back``;
    otherwise returns ``(True, selected_value)``.
    """
    console.print(f"\n [bold]{heading}[/bold]")
    for idx, (flag_label, desc, _val) in enumerate(options, start=1):
        default_tag = " [dim](default)[/dim]" if default_index == idx - 1 else ""
        console.print(
            f"   [bold]{idx})[/bold] [cyan]{flag_label:<14}[/cyan] {desc}{default_tag}"
        )

    default_hint = f" [{default_index + 1}]" if default_index is not None else ""
    while True:
        raw = _prompt(f" Choose{default_hint} (or 'q' to go back): ")
        lowered = raw.lower()
        if not raw and default_index is not None:
            return True, options[default_index][2]
        if raw.isdigit():
            pos = int(raw) - 1
            if 0 <= pos < len(options):
                return True, options[pos][2]
        stripped = lowered.lstrip("-")
        for flag_label, _desc, value in options:
            if lowered == flag_label.lower() or stripped == flag_label.lower().lstrip("-"):
                return True, value
        if lowered in _CANCEL_WORDS:
            return False, None
        console.print(f"  [red]! Invalid choice:[/red] {raw}")


def _format_render_preview(
    psd_path: str,
    output_path: str | None,
    backend: str | None,
    background: str,
    png_sequence: bool,
    wait: bool,
    config_path: FilePath | None,
) -> str:
    """Build the equivalent non-interactive ``psd render`` command string."""
    parts = ["psd", "render", "-i", psd_path]
    if output_path is not None:
        parts.extend(["-o", output_path])
    if backend is not None:
        parts.append(f"--{backend}")
    parts.append(f"--{background}")
    if png_sequence:
        parts.append("--png")
    if wait:
        parts.append("--wait")
    if config_path is not None:
        parts.extend(["--config", config_path.value])
    return " ".join(parts)


class InteractiveStudio:
    """Owns the menu loop and dispatches to the typed command surfaces."""

    def __init__(
        self,
        scripting_command: ScriptingCommand,
        animator_command: AnimatorCommand,
        system_command: SystemCommand,
        scripting_orchestrator: ScriptingAggregate,
        console: Console | None = None,
        debug_command: DebugCommand | None = None,
        system_command_factory: Callable[[FilePath | None], SystemCommand] | None = None,
    ) -> None:
        self._scripting_command = scripting_command
        self._animator_command = animator_command
        self._system_command = system_command
        self._scripting_orchestrator = scripting_orchestrator
        self._console = console if console is not None else Console()
        self._debug_command = debug_command
        self._system_command_factory = system_command_factory
        self._diagnostics = DiagnosticsCommand()
        self._session = SessionState()

    def _resolve_system_command(self, config_path: FilePath | None) -> SystemCommand:
        if config_path is not None and self._system_command_factory is not None:
            return self._system_command_factory(config_path)
        return self._system_command

    # ── actions ───────────────────────────────────────────────
    def action_render(self) -> int:
        """Interactive equivalent of ``psd render`` with guided ``--`` flag choices."""
        psd = self._ensure_psd()
        if psd is None:
            return 1
        output = _ask_optional_output(self._console, "Output path (-o/--output)")

        ok, backend = _choose_option(
            self._console,
            "Rasterizer backend (--cpu / --gpu):",
            [
                ("auto", "Auto-select best available rasterizer", None),
                ("--cpu", "Force CPU software rasterizer (Pillow)", "cpu"),
                ("--gpu", "Force GPU rasterizer (EGL/PyOpenGL); fails if unavailable", "gpu"),
            ],
            default_index=0,
        )
        if not ok:
            return 0

        ok, background = _choose_option(
            self._console,
            "Workspace background (--black / --white / --gray):",
            [
                ("--black", "Black workspace background", "black"),
                ("--white", "White workspace background", "white"),
                ("--gray", "Gray workspace background", "gray"),
            ],
            default_index=0,
        )
        if not ok or background is None:
            return 0

        ok, png_sequence = _choose_option(
            self._console,
            "Output format (--png):",
            [
                ("mp4", "Render MP4 video", False),
                ("--png", "Export PNG frame sequence (frame_%06d.png)", True),
            ],
            default_index=0,
        )
        if not ok or png_sequence is None:
            return 0

        ok, wait = _choose_option(
            self._console,
            "Execution mode (--wait):",
            [
                ("--wait", "Wait for render completion and stream progress", True),
                ("async", "Start/queue job and return Job ID immediately", False),
            ],
            default_index=0,
        )
        if not ok or wait is None:
            return 0

        config_path = _ask_optional_config(self._console)
        output_val = None if output is None else output.value
        preview = _format_render_preview(
            psd.value,
            output_val,
            backend,
            background,
            png_sequence,
            wait,
            config_path,
        )
        self._console.print(f"\n [dim]CLI equivalent:[/dim] {preview}")
        confirm = _prompt(
            f" Start render of {Path(psd.value).name}? [Y/n]: ",
        )
        if confirm.lower() in {"n", "no"}:
            self._console.print("  [yellow]i Render cancelled.[/yellow]")
            return 0

        print()
        sys_cmd = self._resolve_system_command(config_path)
        if wait:
            return self._render_with_progress(
                psd.value,
                output_val,
                system_command=sys_cmd,
                raster_backend=backend,
                png_sequence=png_sequence,
                background=background,
            )
        return sys_cmd.run_start(
            psd.value,
            output_val,
            wait=False,
            png_sequence=png_sequence,
            raster_backend=backend,
            background=background,
        )

    def action_full_render(self) -> int:
        """Backwards-compatible alias for :meth:`action_render`."""
        return self.action_render()

    def _render_with_progress(
        self,
        psd: str,
        output: str | None,
        *,
        system_command: SystemCommand | None = None,
        raster_backend: str | None = None,
        png_sequence: bool = False,
        background: str | None = None,
    ) -> int:
        """Drive one render behind a live rich progress bar (6.1).

        The controller invokes the callback from its worker thread while the main
        thread waits; the ``Progress`` context manager stops and releases the
        cursor before the menu re-prompts, so the live bar never fights an
        ``input()`` call for the terminal.
        """
        target_cmd = system_command if system_command is not None else self._system_command
        with Progress(
            TextColumn("[bold blue]Rendering[/bold blue]"),
            BarColumn(),
            TextColumn("{task.fields[stage]:>11}"),
            TextColumn("[progress.percent]{task.percentage:>5.1f}%"),
            TextColumn("•"),
            TimeElapsedColumn(),
            console=self._console,
        ) as progress:
            task = progress.add_task("render", total=100.0, stage="starting")

            def _update(snapshot: ProgressSnapshotVO) -> None:
                progress.update(
                    task,
                    completed=float(snapshot.percent),
                    stage=snapshot.progress.stage.value,
                )

            return target_cmd.run_render(
                psd,
                output,
                raster_backend=raster_backend,
                progress_callback=_update,
                png_sequence=png_sequence,
                background=background,
            )

    def action_job(self) -> int:
        """Interactive equivalent of ``psd job <list|status|cancel> [--id <run-id>]``."""
        ok, sub = _choose_option(
            self._console,
            "Job command (psd job <subcommand>):",
            [
                ("list", "List all active, queued, and terminal jobs", "list"),
                ("status", "Poll status of a job (--id <run-id>)", "status"),
                ("cancel", "Cancel an active or queued job (--id <run-id>)", "cancel"),
            ],
            default_index=0,
        )
        if not ok or sub is None:
            return 0
        if sub == "list":
            return self._system_command.run_job_list()

        raw_id = _prompt("Job ID (--id <run-id>, press Enter for active job): ")
        if raw_id.lower() in _CANCEL_WORDS:
            return 0
        run_id = raw_id or None
        if sub == "status":
            return self._system_command.run_status(run_id)
        try:
            code = self._system_command.run_cancel(run_id)
        except CliExecutionError:
            self._console.print("  [red]! No matching active or queued render to cancel.[/red]")
            return 1
        self._console.print("  [yellow]i Cancellation requested.[/yellow]")
        return code

    def action_debug(self) -> int:
        """Interactive equivalent of ``psd debug <inspect|mockup|cursor> <file.psd>``."""
        if self._debug_command is None:
            self._console.print("  [red]! Debug command is not configured.[/red]")
            return 1
        ok, sub = _choose_option(
            self._console,
            "Debug subcommand (psd debug <subcommand>):",
            [
                ("inspect", "Safe-area inspection audit (-j/--json)", "inspect"),
                ("mockup", "Render design mockup frames (-f, -o, --contact-sheet)", "mockup"),
                ("cursor", "Render isolated cursor overlay frames (-f, -o)", "cursor"),
            ],
            default_index=0,
        )
        if not ok or sub is None:
            return 0
        psd = self._ensure_psd()
        if psd is None:
            return 1

        if sub == "inspect":
            ok, as_json = _choose_option(
                self._console,
                "Output format (-j / --json):",
                [
                    ("text", "Human-readable inspection summary", False),
                    ("--json", "Machine-readable JSON output (-j/--json)", True),
                ],
                default_index=0,
            )
            if not ok or as_json is None:
                return 0
            return self._debug_command.run_inspect(psd, as_json=as_json)

        frame_index = _ask_optional_int(self._console, "Target frame index (-f/--frame)")
        output_dir = _ask_optional_dir(self._console, "Output directory (-o/--output-dir)")
        if sub == "mockup":
            ok, contact_sheet = _choose_option(
                self._console,
                "Contact sheet (--contact-sheet):",
                [
                    ("no", "Do not generate contact sheet", False),
                    ("--contact-sheet", "Generate contact sheet for debug frames", True),
                ],
                default_index=0,
            )
            if not ok or contact_sheet is None:
                return 0
            return self._debug_command.run_mockup(
                psd,
                frame_index=frame_index,
                output_dir=output_dir,
                contact_sheet=contact_sheet,
            )

        return self._debug_command.run_cursor(
            psd,
            frame_index=frame_index,
            output_dir=output_dir,
        )

    def action_scripting(self) -> int:
        """Interactive equivalent of ``psd scripting <parse|validate|classify|run-pipeline>``."""
        ok, sub = _choose_option(
            self._console,
            "Scripting subcommand (psd scripting <subcommand>):",
            [
                ("parse", "List ordered layer names from a PSD", "parse"),
                ("validate", "Validate PSD opens and check dimensions/layers", "validate"),
                ("classify", "Classify layers and show reveal style per layer", "classify"),
                ("run-pipeline", "Generate Scripting manifest JSON", "run-pipeline"),
            ],
            default_index=3,
        )
        if not ok or sub is None:
            return 0

        psd = self._ensure_psd()
        if psd is None:
            return 1
        if sub == "parse":
            return self._scripting_command.run_parse(psd)
        if sub == "validate":
            return self._scripting_command.run_validate(psd)
        if sub == "classify":
            return self._scripting_command.run_classify(psd)

        output = _ask_optional_output(self._console, "Manifest output path (-o)")
        manifest_output = ManifestPathVO(value=output.value) if output else None
        return self._scripting_command.run_pipeline(
            psd,
            output_path=manifest_output,
        )

    def action_scripting_manifest(self) -> int:
        """Backwards-compatible helper for scripting manifest generation."""
        psd = self._ensure_psd()
        if psd is None:
            return 1
        output = _ask_optional_output(self._console, "Manifest output path")
        manifest_output = ManifestPathVO(value=output.value) if output else None
        return self._scripting_command.run_pipeline(
            psd,
            output_path=manifest_output,
        )

    def action_animator(self) -> int:
        """Interactive equivalent of ``psd animator <file.psd | manifest.json>``."""
        ok, mode = _choose_option(
            self._console,
            "Animator input source (psd animator <file.psd | manifest.json>):",
            [
                ("psd", "From PSD file (.psd): run scripting then animator", "psd"),
                ("json", "From Scripting manifest (.json): run animator directly", "json"),
            ],
            default_index=0,
        )
        if not ok or mode is None:
            return 0
        if mode == "json":
            manifest = _ask_file_path(self._console, "Scripting manifest JSON", (".json",))
            if manifest is None:
                return 1
            return self._animator_command.run_pipeline(manifest)

        psd = self._ensure_psd()
        if psd is None:
            return 1
        return self._animator_command.run_psd_pipeline(
            psd,
            scripting=self._scripting_orchestrator,
        )

    def action_animator_manifest(self) -> int:
        """Backwards-compatible alias for :meth:`action_animator`."""
        return self.action_animator()

    def action_validate(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        return self._scripting_command.run_validate(psd)

    def action_classify(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        return self._scripting_command.run_classify(psd)

    def action_account(self) -> int:
        """Interactive equivalent of ``psd account <list|create|delete> [username]``."""
        ok, sub = _choose_option(
            self._console,
            "Account subcommand (psd account <subcommand>):",
            [
                ("list", "List all user accounts", "list"),
                ("create", "Create a new user account", "create"),
                ("delete", "Delete an existing user account", "delete"),
            ],
            default_index=0,
        )
        if not ok or sub is None:
            return 0
        if sub == "list":
            names = list_usernames()
            if not names:
                self._console.print("  [dim]i No accounts found.[/dim]")
            else:
                for name in names:
                    print(name)
            return 0

        username = _prompt("Username (or 'q' to go back): ")
        if not username or username.lower() in _CANCEL_WORDS:
            return 0
        if sub == "create":
            password = os.environ.get("PSD_ACCOUNT_PASSWORD")
            if password is None:
                password = getpass.getpass("Password: ")
            create_account(username, password)
            print(f"Created account: {username}")
            return 0

        if not delete_account(username):
            self._console.print(f"  [red]! Account not found:[/red] {username}")
            return 1
        print(f"Deleted account: {username}")
        return 0

    def action_init(self) -> int:
        """Interactive equivalent of ``psd init [target-dir]``."""
        raw = _prompt("Target directory (press Enter for current directory, 'q' to cancel): ")
        if raw.lower() in _CANCEL_WORDS:
            return 0
        target_dir = raw or None
        return self._system_command.run_init(target_dir)

    def action_cancel(self) -> int:
        try:
            code = self._system_command.run_cancel()
        except CliExecutionError:
            self._console.print("  [red]! No active render to cancel.[/red]")
            return 1
        self._console.print("  [yellow]i Cancellation requested.[/yellow]")
        return code

    def action_help(self) -> int:
        self._console.print(
            "\nClassic CLI equivalents:\n"
            "  render  -> psd render -i <input.psd> [-o <output.mp4>] [--cpu|--gpu] [--black|--white|--gray] [--wait] [--png] [--config <path>]\n"
            "  job     -> psd job <list|status|cancel> [--id <run-id>]\n"
            "  debug   -> psd debug <mockup|cursor|inspect> <file.psd> [-f <int>] [-o <dir>] [--contact-sheet] [-j|--json]\n"
            "  account -> psd account <create|list|delete> [username]\n"
            "  init    -> psd init [target-dir]\n"
            "\nOutputs follow the per-PSD XDG layout:\n"
            "  ~/.local/share/psd-timelapse/<psd-name>/{manifest/, log/, <name>.mp4}\n"
        )
        return 0

    # ── helpers ───────────────────────────────────────────────
    def _ensure_psd(self) -> PsdFilePathVO | None:
        if self._session.current_psd is not None:
            reuse = _prompt(
                f"Use current PSD ({self._session.current_psd.value})? [Y/n]: ",
            )
            if reuse.lower() not in {"n", "no"}:
                return self._session.current_psd
        psd = _ask_psd_path(self._console)
        if psd is not None:
            self._session.current_psd = psd
        return psd

    def _menu_rows(self) -> list[tuple[str, str, str, Callable[[], int]]]:
        return [
            (
                "1",
                "r",
                "render  : PSD → MP4/PNG (-i, -o, --cpu/--gpu, --black/--white/--gray, --wait, --png)",
                self.action_render,
            ),
            (
                "2",
                "j",
                "job     : Manage jobs (list, status, cancel, --id)",
                self.action_job,
            ),
            (
                "3",
                "d",
                "debug   : Visual debugging & safe-area audits (mockup, cursor, inspect)",
                self.action_debug,
            ),
            (
                "4",
                "a",
                "account : Manage user accounts (create, list, delete)",
                self.action_account,
            ),
            (
                "5",
                "i",
                "init    : Initialize .psdtimelapse workspace symlink ([target-dir])",
                self.action_init,
            ),
            (
                "6",
                "h",
                "help    : Show help & CLI equivalents (-h, --help)",
                self.action_help,
            ),
        ]

    def render_menu(self) -> str:
        psd = (
            self._session.current_psd.value
            if self._session.current_psd
            else "(not set)"
        )
        cols = self._console.width or shutil.get_terminal_size().columns
        self._console.print(_render_banner(cols))
        self._console.print(f" PSD file : {psd}")
        self._console.print(" Output   : per-PSD XDG layout (or asked when needed)\n")
        for number, letter, outcome, _action in self._menu_rows():
            self._console.print(
                f" [bold]{number})[/bold] [bold cyan]{letter.upper()}[/bold cyan] {outcome}"
            )
        self._console.print(" [bold]0[/bold] [bold cyan]Q[/bold cyan] exit      : Exit\n")
        return _prompt("Choose an option: ")

    def run_once(self, choice: str) -> int | None:
        """Execute one menu choice. Returns None when choice exits the loop."""
        normalized = choice.strip().lower()
        actions = {
            number: action for number, _letter, _outcome, action in self._menu_rows()
        }
        actions.update(
            {
                letter.lower(): action
                for _number, letter, _outcome, action in self._menu_rows()
            }
        )
        if normalized in {"0", "", "q"}:
            return None
        action = actions.get(normalized)
        if action is None:
            self._console.print(f"  [red]! Unknown option: {choice}[/red]\n")
            return 1
        try:
            return action()
        except (
            CliError,
            CommonDomainError,
            PipelineStateError,
            PsdValidationError,
            AnimatorError,
            CompositorError,
            RendererError,
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:
            return self._report_error(exc)

    def _report_error(self, exc: BaseException) -> int:
        """Print one failure as its taxonomy code plus a remediation hint (6.3).

        The studio previously showed a bare ``! Error: {exc}``, discarding the
        error code the rest of the CLI is built around. It now reads code and
        message from the same ``DiagnosticsCommand`` the ``-j`` path serializes,
        so the human path and the machine path agree on what failed.
        """
        raw, message = self._diagnostics.error_fields(exc)
        code = next((c for c in SystemErrorCode if c.value == raw), None) or next(
            (c for c in CliErrorCode if c.value == raw), None
        )
        self._console.print(f"  [red]! {raw}: {message}[/red]")
        hint = _REMEDIATION_HINTS.get(code) if code is not None else None
        if hint:
            self._console.print(f"    [dim]→ {hint}[/dim]")
        return 1


__all__: tuple[str, ...] = ("InteractiveStudio", "SessionState")
