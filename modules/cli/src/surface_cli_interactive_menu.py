"""Interactive terminal studio for PSD Timelapse (English UI).

A guided menu so users never have to memorize CLI commands. This is an
additional convenience layer — every action delegates to the same typed
command surfaces that the classic ``psd-timelapse`` commands use. All
collaborators are injected by the root entrypoint (no root-layer imports
here, keeping the dependency direction one-way).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate

BANNER = """\
==============================
 PSD Timelapse Interactive
==============================
"""

_CANCEL_WORDS = frozenset({"q", "quit", "cancel", "back"})


def _prompt(message: str) -> str:
    try:
        return input(message).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise StopIteration from None


def _ask_psd_path() -> PsdFilePathVO | None:
    """Loop until an existing .psd file is given, or the user cancels."""
    while True:
        raw = _prompt("Enter PSD file path (or 'q' to go back): ")
        if raw.lower() in _CANCEL_WORDS:
            return None
        candidate = Path(raw).expanduser()
        if not candidate.is_file():
            print(f"  ! File not found: {candidate}")
            continue
        if candidate.suffix.lower() != ".psd":
            print(
                f"  ! Unsupported extension '{candidate.suffix}' "
                "— only .psd is accepted"
            )
            continue
        return PsdFilePathVO(value=str(candidate.resolve()))


def _ask_optional_output(label: str = "Output path") -> FilePath | None:
    raw = _prompt(f"{label} (press Enter for automatic per-PSD location): ")
    if not raw or raw.lower() in _CANCEL_WORDS:
        print("  i Output: automatic per-PSD XDG layout")
        return None
    return FilePath(value=str(Path(raw).expanduser()))


class InteractiveStudio:
    """Owns the menu loop and dispatches to the typed command surfaces."""

    def __init__(
        self,
        scripting_command: ScriptingCommand,
        animator_command: AnimatorCommand,
        system_command: SystemCommand,
        scripting_orchestrator: ScriptingAggregate,
    ) -> None:
        self._scripting_command = scripting_command
        self._animator_command = animator_command
        self._system_command = system_command
        self._scripting_orchestrator = scripting_orchestrator
        self._current_psd: PsdFilePathVO | None = None

    # ── actions ───────────────────────────────────────────────
    def action_full_render(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        output = _ask_optional_output("MP4 output path")

        confirm = _prompt(f"\n Start render of {Path(psd.value).name}? [Y/n]: ")
        if confirm.lower() in {"n", "no"}:
            print("  i Render cancelled.")
            return 0

        print()
        return self._system_command.run_render(
            psd.value, output.value if output else None
        )

    def action_scripting_manifest(self) -> int:
        psd = self._ensure_psd()
        if psd is None:
            return 1
        output = _ask_optional_output("Manifest output path")
        manifest_output = (
            ManifestPathVO(value=output.value) if output else None
        )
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

    def action_help(self) -> int:
        print(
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
        if self._current_psd is not None:
            reuse = _prompt(
                f"Use current PSD ({self._current_psd.value})? [Y/n]: "
            )
            if reuse.lower() not in {"n", "no"}:
                return self._current_psd
        psd = _ask_psd_path()
        if psd is not None:
            self._current_psd = psd
        return psd

    def render_menu(self) -> str:
        psd = self._current_psd.value if self._current_psd else "(not set)"
        print(BANNER)
        print(f" PSD file : {psd}")
        print(" Output   : per-PSD XDG layout (or asked when needed)\n")
        print(" 1) Full render          (PSD -> MP4)")
        print(" 2) Scripting manifest   (planning stage)")
        print(" 3) Animator manifest    (motion keyframes)")
        print(" 4) Validate a PSD")
        print(" 5) Classify layers")
        print(" 6) Help & CLI equivalents")
        print(" 0) Exit\n")
        return _prompt("Choose an option: ")

    def run_once(self, choice: str) -> int | None:
        """Execute one menu choice. Returns None when choice exits the loop."""
        actions: dict[str, Callable[[], int]] = {
            "1": self.action_full_render,
            "2": self.action_scripting_manifest,
            "3": self.action_animator_manifest,
            "4": self.action_validate,
            "5": self.action_classify,
            "6": self.action_help,
        }
        if choice in {"0", "", "q"}:
            return None
        action = actions.get(choice)
        if action is None:
            print(f"  ! Unknown option: {choice}\n")
            return 1
        try:
            return action()
        except (
            FileNotFoundError,
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:
            print(f"  ! Error: {exc}")
            return 1


__all__: tuple[str, ...] = ("InteractiveStudio",)
