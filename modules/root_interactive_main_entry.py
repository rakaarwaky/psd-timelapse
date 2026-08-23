"""Interactive terminal entrypoint — ``psd`` / ``psd-timelapse`` (no args)."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.cli.src.surface_cli_animator_command import AnimatorCommand
from modules.cli.src.surface_cli_interactive_menu import InteractiveStudio
from modules.cli.src.surface_cli_scripting_command import ScriptingCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.system.src.root_system_container import SystemContainer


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
            choice = studio._render_menu()
        except StopIteration:
            break
        result = studio.run_once(choice)
        if result is None:
            print("Goodbye!")
            break
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Launch the interactive studio.

    ``argv=None`` follows the process argv (console-script behavior):
        psd                        -> interactive studio
        psd <classic subcommand>   -> forwarded to the classic CLI
    Call ``main([])`` to force interactive mode programmatically.
    """
    extra = list(sys.argv[1:] if argv is None else argv)
    if extra:
        from modules.root_cli_main_entry import main as classic_main

        return classic_main(extra)
    return run_studio()


if __name__ == "__main__":
    raise SystemExit(main())
