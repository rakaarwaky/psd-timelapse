"""Machine-readable diagnostics formatting for the local CLI surface."""

from __future__ import annotations

import json
from collections.abc import Sequence

from modules.shared.src.cli.taxonomy_cli_error import CliError, CliErrorCode
from modules.shared.src.common.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.scripting.taxonomy_scripting_error import PsdValidationError
from modules.shared.src.system.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)

_JSON_FLAGS = frozenset({"-j", "--json"})
_JSON_COMMANDS = frozenset({"job"})
_SYSTEM_ALIAS_COMMAND = "system"
_SYSTEM_ALIAS_RENDER_SUBCOMMAND = "run"

ErrorCode = CliErrorCode | SystemErrorCode


class DiagnosticsCommand:
    """Render CLI failures as the shared JSON error envelope for machine consumers."""

    def json_mode_requested(self, argv: Sequence[str]) -> bool:
        """Return whether one invocation asked for machine-readable output.

        JSON mode is opt-in through ``-j``/``--json`` and implicit for every ``job``
        subcommand (and the ``system`` alias of them), which already print JSON.
        """
        if any(argument in _JSON_FLAGS for argument in argv):
            return True
        if not argv:
            return False
        command = argv[0]
        if command in _JSON_COMMANDS:
            return True
        if command != _SYSTEM_ALIAS_COMMAND:
            return False
        return len(argv) < 2 or argv[1] != _SYSTEM_ALIAS_RENDER_SUBCOMMAND

    def error_envelope(self, exc: BaseException) -> dict[str, object]:
        """Build the deterministic error envelope for one exception."""
        code, message, stage = self._describe(exc)
        return {
            "ok": False,
            "error": {"code": code.value, "message": message, "stage": stage},
        }

    def error_fields(self, exc: BaseException) -> tuple[str, str]:
        """Return the error code and message as plain strings for human display."""
        code, message, _stage = self._describe(exc)
        return code.value, message

    def print_error_envelope(self, exc: BaseException) -> None:
        """Print one failure envelope to stdout, the machine-readable channel."""
        print(json.dumps(self.error_envelope(exc), indent=2))

    def _describe(self, exc: BaseException) -> tuple[ErrorCode, str, str | None]:
        """Resolve the taxonomy code, actionable message, and stage of a failure."""
        if isinstance(exc, CliError):
            return exc.code, self._without_code_prefix(exc.code, str(exc)), None
        if isinstance(exc, SystemControllerError):
            return exc.code, exc.message.value, exc.stage.value
        if isinstance(exc, PipelineStateError):
            stage = None if exc.stage is None else exc.stage.value
            return CliErrorCode.EXECUTION_FAILED, str(exc), stage
        if isinstance(exc, PsdValidationError):
            return CliErrorCode.VALIDATION_FAILED, str(exc), None
        if isinstance(exc, FileNotFoundError):
            return CliErrorCode.MISSING_FILE, str(exc), None
        return CliErrorCode.EXECUTION_FAILED, str(exc), None

    @staticmethod
    def _without_code_prefix(code: CliErrorCode, message: str) -> str:
        """Drop the human-readable code prefix so the envelope never repeats it."""
        prefix = f"{code.value}: "
        return message.removeprefix(prefix)


__all__ = ("DiagnosticsCommand",)
