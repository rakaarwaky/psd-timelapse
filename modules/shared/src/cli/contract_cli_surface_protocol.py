"""Protocol for the CLI surface delegate boundary.

One protocol class per CLI surface role the FRD declares. The concrete
implementation lives in the CLI surface layer (modules/cli/src/surface_*_command.py)
and the protocol is the type-annotation target used by the CLI entrypoint.
"""

from abc import ABC
from collections.abc import Callable
from pathlib import Path

from modules.shared.src.cli.taxonomy_cli_error import CliError
from modules.shared.src.cli.taxonomy_cli_vo import CliErrorCode


class ICliSurfaceProtocol(ABC):
    """Contract for one CLI surface command handler.

    A surface handler accepts a parsed argument namespace and returns an
    exit code. It delegates all domain work to the matching aggregate and
    never implements parsing, classification, timeline, compositing, or
    encoding behavior of its own.
    """

    def run(self, args: object) -> int:
        """Execute one command and return the process exit code."""
        ...


class ICliDiagnosticsProtocol(ABC):
    """Contract for CLI diagnostic output formatting.

    Formats human-readable diagnostics for Scripting and Animator operations
    and structured JSON for System state, progress, result, and configuration.
    """

    def format_diagnostics(self, operation: str, result: object) -> str:
        """Return a human-readable diagnostic string for one operation result."""
        ...

    def format_error_envelope(self, error: CliError) -> str:
        """Return the machine-readable JSON error envelope for one CLI failure."""
        ...


class ICliWorkspaceProtocol(ABC):
    """Contract for CLI local workspace initialization.

    Points one local workspace at the XDG data and virtualenv directories and
    records the two link names in the target .gitignore.
    """

    def init_workspace(self, target_dir: Path | None = None) -> dict:
        """Initialize the local workspace and return the controller result object."""
        ...


class ICliStudioProtocol(ABC):
    """Contract for the interactive studio menu loop.

    Opens the menu loop, dispatches each numbered choice to the same typed
    command surfaces the classic verbs use, and ends on 0, q, or an empty
    answer.
    """

    def run_studio(self) -> int:
        """Run the interactive studio menu loop and return the exit code."""
        ...


class ICliPayloadProtocol(ABC):
    """Contract for CLI success payload shape.

    A JSON-emitting success command prints a fixed top-level key set that a
    consumer can predict, pinned per command by the FR-CLI-007 table.
    """

    def success_payload_keys(self, command: str) -> tuple[str, ...]:
        """Return the pinned top-level key set for one success command."""
        ...


class ICliArgumentProtocol(ABC):
    """Contract for CLI argument parsing and validation.

    Shows the actual usage block for help and missing command input, rejects
    unknown commands and malformed subcommands with exit code 2, and verifies
    regular input files before invoking an aggregate.
    """

    def parse_and_validate(self, argv: list[str]) -> int:
        """Parse and validate one CLI invocation and return the exit code."""
        ...


class ICliDelegationProtocol(ABC):
    """Contract for CLI business operation delegation.

    The CLI calls Scripting, Animator, or System aggregates and does not
    duplicate parsing, classification, duration, sequencing, compositing,
    state-machine, or encoding logic.
    """

    def delegate(self, verb: str, args: object) -> int:
        """Delegate one CLI verb to the matching aggregate and return the exit code."""
        ...


__all__ = [
    "ICliArgumentProtocol",
    "ICliDelegationProtocol",
    "ICliDiagnosticsProtocol",
    "ICliPayloadProtocol",
    "ICliStudioProtocol",
    "ICliSurfaceProtocol",
    "ICliWorkspaceProtocol",
]
