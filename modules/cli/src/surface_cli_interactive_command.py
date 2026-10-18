"""Interactive terminal studio for PSD Timelapse (English UI).

A guided menu so users never have to memorize CLI commands. This is an
additional convenience layer; every action delegates to the same typed
command surfaces that the classic ``psd-timelapse`` commands use. All
collaborators are injected by the root entrypoint (no root-layer imports
here, keeping the dependency direction one-way).
"""

from __future__ import annotations

import glob
import importlib.util
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
)

from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_diagnostics_command import DiagnosticsCommand
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.shared.src.animator.taxonomy_animator_error import AnimatorError
from modules.shared.src.cli.taxonomy_cli_error import CliError, CliExecutionError
from modules.shared.src.cli.taxonomy_cli_vo import CliErrorCode
from modules.shared.src.common.taxonomy_common_error import CommonDomainError
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.common.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.compositor.taxonomy_compositor_error import CompositorError
from modules.shared.src.renderer.taxonomy_renderer_error import RendererError
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_error import PsdValidationError
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode
from modules.shared.src.system.taxonomy_system_vo import ProgressSnapshotVO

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
    SystemErrorCode.ACTIVE_JOB_CONFLICT: "A render is already running; cancel it first (option 8).",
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


def _prompt(console: Console, message: str) -> str:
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


def _ask_psd_path(console: Console) -> PsdFilePathVO | None:
    """Loop until an existing .psd file is given, or the user cancels."""
    while True:
        raw = _prompt(console, "Enter PSD file path (or 'q' to go back): ")
        if raw.lower() in _CANCEL_WORDS:
            return None
        candidate = Path(raw).expanduser()
        if not candidate.is_file():
            console.print(f"  [red]! File not found:[/red] {candidate}")
            continue
        if candidate.suffix.lower() != ".psd":
            console.print(
                f"  [red]! Unsupported extension '{candidate.suffix}'[/red]"
                ": only .psd is accepted"
            )
            continue
        return PsdFilePathVO(value=str(candidate.resolve()))


def _ask_optional_output(
    console: Console, label: str = "Output path"
) -> FilePath | None:
    while True:
        raw = _prompt(
            console, f"{label} (press Enter for automatic per-PSD location): "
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


class InteractiveStudio:
    """Owns the menu loop and dispatches to the typed command surfaces."""

    def __init__(
        self,
        scripting_command: ScriptingCommand,
        animator_command: AnimatorCommand,
        system_command: SystemCommand,
        scripting_orchestrator: ScriptingAggregate,
        console: Console | None = None,
    ) -> None:
        self._scripting_command = scripting_command
        self._animator_command = animator_command
        self._system_command = system_command
        self._scripting_orchestrator = scripting_orchestrator
        self._console = console if console is not None else Console()
        self._diagnostics = DiagnosticsCommand()
        self._session = SessionState()

    @property
    def _current_psd(self) -> PsdFilePathVO | None:
        """Backward-compatible view onto the session's current PSD."""
        return self._session.current_psd

    @_current_psd.setter
    def _current_psd(self, value: PsdFilePathVO | None) -> None:
        self._session.current_psd = value

    # ── actions ───────────────────────────────────────────────
    def action_full_render(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        output = _ask_optional_output(self._console, "MP4 output path")

        confirm = _prompt(
            self._console,
            f"\n Start render of {Path(psd.value).name}? [Y/n]: ",
        )
        if confirm.lower() in {"n", "no"}:
            self._console.print("  [yellow]i Render cancelled.[/yellow]")
            return 0

        print()
        return self._render_with_progress(
            psd.value, None if output is None else output.value
        )

    def _render_with_progress(self, psd: str, output: str | None) -> int:
        """Drive one render behind a live rich progress bar (6.1).

        The controller invokes the callback from its worker thread while the main
        thread waits; the ``Progress`` context manager stops and releases the
        cursor before the menu re-prompts, so the live bar never fights an
        ``input()`` call for the terminal.
        """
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

            return self._system_command.run_render(
                psd, output, progress_callback=_update
            )

    def action_scripting_manifest(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        output = _ask_optional_output(self._console, "Manifest output path")
        manifest_output = ManifestPathVO(value=output.value) if output else None
        return self._scripting_command.run_pipeline(
            psd,
            output_path=manifest_output,
        )

    def action_animator_manifest(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        return self._animator_command.run_psd_pipeline(
            psd,
            scripting=self._scripting_orchestrator,
        )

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
            "  Full render        -> psd-timelapse system run <file.psd>\n"
            "  Scripting manifest -> psd-timelapse scripting run-pipeline <file.psd>\n"
            "  Animator manifest  -> psd-timelapse animator <file.psd|manifest.json>\n"
            "  Validate           -> psd-timelapse scripting validate <file.psd>\n"
            "  Classify           -> psd-timelapse scripting classify <file.psd>\n"
            "\nOutputs follow the per-PSD XDG layout:\n"
            "  ~/.local/share/psd-timelapse/<psd-name>/{manifest/, log/, <name>.mp4}\n"
        )
        return 0

    # ── helpers ───────────────────────────────────────────────
    def _ensure_psd(self) -> PsdFilePathVO | None:
        if self._session.current_psd is not None:
            reuse = _prompt(
                self._console,
                f"Use current PSD ({self._session.current_psd.value})? [Y/n]: ",
            )
            if reuse.lower() not in {"n", "no"}:
                return self._session.current_psd
        psd = _ask_psd_path(self._console)
        if psd is not None:
            self._session.current_psd = psd
        return psd

    def _menu_rows(self) -> list[tuple[str, str, str, Callable[[], int]]]:
        psd = (
            self._session.current_psd.value
            if self._session.current_psd
            else "(not set)"
        )
        return [
            (
                "1",
                "r",
                "Full render: PSD → MP4 (lands per-PSD XDG layout)",
                self.action_full_render,
            ),
            (
                "2",
                "s",
                f"Scripting manifest: plan the reveal layers ({psd})",
                self.action_scripting_manifest,
            ),
            (
                "3",
                "a",
                "Animator manifest: keyframe motion from the plan",
                self.action_animator_manifest,
            ),
            (
                "4",
                "v",
                "Validate a PSD: check it opens and has layers",
                self.action_validate,
            ),
            (
                "5",
                "c",
                "Classify layers: show reveal style per layer",
                self.action_classify,
            ),
            ("6", "x", "Cancel the active render", self.action_cancel),
            ("7", "h", "Help & CLI equivalents", self.action_help),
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
        self._console.print(" [bold]0[/bold] [bold cyan]Q[/bold cyan] Exit\n")
        return _prompt(self._console, "Choose an option: ")

    def run_once(self, choice: str) -> int | None:
        """Execute one menu choice. Returns None when choice exits the loop."""
        actions = {
            number: action for number, _letter, _outcome, action in self._menu_rows()
        }
        actions.update(
            {
                letter.lower(): action
                for _number, letter, _outcome, action in self._menu_rows()
            }
        )
        if choice in {"0", "", "q"}:
            return None
        action = actions.get(choice)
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
            FileNotFoundError,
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
