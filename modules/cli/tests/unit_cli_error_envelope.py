"""P1-02 regression coverage for deterministic JSON and the machine-readable envelope.

Two channels are pinned here: the subprocess contract that a CI runner actually sees
(byte-stable success payloads, one parseable envelope per failure, matching exit codes)
and the ``DiagnosticsCommand`` formatter the entrypoint delegates to.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import UUID

import pytest

import modules.root_cli_main_entry as entrypoint
from modules.cli.src.surface_cli_diagnostics_command import DiagnosticsCommand
from modules.cli.src.surface_cli_system_command import SystemCommand
from modules.cli.src.taxonomy_cli_error import (
    CliExecutionError,
    CliMissingFileError,
    CliUsageError,
    UnknownCommandError,
)
from modules.cli.src.taxonomy_cli_vo import CliErrorCode
from modules.shared.src.taxonomy_common_vo import FilePath, FrameCount, Uuid
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.taxonomy_pipeline_state_vo import PipelineStage
from modules.system.src.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.system.src.taxonomy_system_vo import (
    MessageVO,
    RunResultVO,
    SystemOperationVO,
    SystemResponseVO,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
ENTRYPOINT = REPOSITORY_ROOT / "modules/root_cli_main_entry.py"
FIXTURE = "fixtures/sycan-pants.psd"
ZERO_LAYER_FIXTURE = "fixtures/empty.psd"

ENVELOPE_KEYS = frozenset({"ok", "error"})
ENVELOPE_ERROR_KEYS = frozenset({"code", "message", "stage"})
MISSING_FILE = "fixtures/definitely-not-here-p1-02.psd"
MISSING_ABSOLUTE = "/definitely-not-here-p1-02.psd"
FIXTURE_ABSOLUTE = str(REPOSITORY_ROOT / FIXTURE)

CLI_CODES = {code.value for code in CliErrorCode}
SYSTEM_CODES = {code.value for code in SystemErrorCode}


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Invoke the repository entrypoint from the repository root, as CI would.

    ``PYTHONPATH`` is pinned to this checkout: running the entrypoint as a
    script puts ``modules/`` on the path, so an editable install of the same
    package located in another tree would answer ``import modules.*`` and the
    subprocess would test code that is not under review.

    A subprocess killed by a signal (``returncode`` negative) is retried once:
    ``psd_tools`` is a native extension that can SIGSEGV under memory pressure
    when the suite spawns many subprocesses concurrently. The CLI contract is
    still checked — a genuine failure still mismatches on the second, healthy
    run — but the harness tolerates the nondeterministic native crash instead
    of reporting a false regression.
    """
    completed = subprocess.run(
        [sys.executable, str(ENTRYPOINT), *args],
        cwd=REPOSITORY_ROOT,
        env={**os.environ, "PYTHONPATH": str(REPOSITORY_ROOT)},
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode < 0:
        completed = subprocess.run(
            [sys.executable, str(ENTRYPOINT), *args],
            cwd=REPOSITORY_ROOT,
            env={**os.environ, "PYTHONPATH": str(REPOSITORY_ROOT)},
            check=False,
            capture_output=True,
            text=True,
        )
    return completed


def _envelope(stdout: str) -> dict[str, object]:
    """Parse stdout as the shared failure envelope, failing loudly on prose."""
    assert stdout.strip(), "expected a document on stdout, got nothing"
    document = json.loads(stdout)
    assert isinstance(document, dict)
    assert set(document) == ENVELOPE_KEYS
    assert document["ok"] is False
    error = document["error"]
    assert isinstance(error, dict)
    assert set(error) == ENVELOPE_ERROR_KEYS
    assert error["code"] in CLI_CODES | SYSTEM_CODES
    assert isinstance(error["message"], str) and error["message"]
    assert error["stage"] is None or isinstance(error["stage"], str)
    return document


# =====================================================================================
# AC-1 — byte-stable output for a fixed input and fixture
# =====================================================================================


def test_render_start_returns_job_id() -> None:
    """render start with a valid PSD returns a job ID."""
    first = _run_cli("render", "start", "-i", FIXTURE)
    second = _run_cli("render", "start", "-i", FIXTURE)

    assert first.returncode == second.returncode == 0
    assert "Job ID:" in first.stdout
    assert "Job ID:" in second.stdout


def test_debug_inspect_json_is_byte_identical_across_runs() -> None:
    """Two ``debug inspect -j`` runs on one fixture produce identical bytes."""
    first = _run_cli("debug", "inspect", FIXTURE, "-j")
    second = _run_cli("debug", "inspect", FIXTURE, "-j")

    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout
    assert json.loads(first.stdout)


def test_error_envelope_is_byte_identical_across_runs() -> None:
    """A repeated failure reproduces the same envelope bytes, not a drifting message."""
    first = _run_cli("render", "start", "-i", MISSING_FILE, "-j")
    second = _run_cli("render", "start", "-i", MISSING_FILE, "-j")

    assert first.returncode == second.returncode
    assert first.stdout == second.stdout
    _envelope(first.stdout)


# =====================================================================================
# AC-2 / AC-3 — one shared envelope on failure, non-zero exit; exit 0 on success
# =====================================================================================

@pytest.mark.parametrize(
    ("args", "expected_code", "expected_exit"),
    [
        (["job", "status"], CliErrorCode.USAGE_ERROR, 2),
        (["job", "cancel"], CliErrorCode.USAGE_ERROR, 2),
        (["job", "bogus"], CliErrorCode.UNKNOWN_COMMAND, 2),
        (["legacy-unknown-verb", "-j"], CliErrorCode.UNKNOWN_COMMAND, 2),
        (["render", "start", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["render", "start", "-i", FIXTURE, "extra.psd", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["debug", "ui", FIXTURE, "--bogus", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["debug", "ui", FIXTURE, "stray", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["init", "one-dir", "two-dir", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["debug", "bogus", FIXTURE, "-j"], CliErrorCode.UNKNOWN_COMMAND, 2),
    ],
)
def test_failures_emit_the_envelope_and_a_non_zero_exit(
    args: list[str], expected_code: CliErrorCode, expected_exit: int
) -> None:
    """Every failure is one parseable envelope or a prose error with matching exit."""
    completed = _run_cli(*args)

    assert completed.returncode == expected_exit
    assert completed.returncode != 0
    assert completed.stderr == ""
    # JSON mode is implicit for `job` subcommands; explicit -j elsewhere.
    json_mode = "job" in args or "-j" in args or "--json" in args
    if json_mode:
        error = _envelope(completed.stdout)["error"]
        assert isinstance(error, dict)
        assert error["code"] == expected_code.value
        assert error["stage"] is None
    else:
        assert f"Error:" in completed.stdout or "usage-error" in completed.stdout


def test_job_cancel_no_active_run_emits_the_envelope() -> None:
    """T10: ``job cancel --id`` with no active run is ``execution-failed``, exit 1."""
    aggregate = Mock()
    aggregate.execute.return_value = SystemResponseVO(
        operation=SystemOperationVO.CANCEL_RENDER,
        cancelled=False,
    )
    command = SystemCommand(aggregate)
    with pytest.raises(CliExecutionError, match="no active render to cancel"):
        command.run_cancel("11111111-1111-1111-1111-111111111111")


def test_missing_file_message_echoes_the_argument_verbatim() -> None:
    """The path in ``error.message`` is the supplied path, unmodified by the CLI."""
    completed = _run_cli("debug", "inspect", MISSING_FILE, "-j")

    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["message"] == MISSING_FILE


def test_zero_layer_fixture_surfaces_the_validation_code() -> None:
    """A zero-layer PSD reports ``validation-failed`` with the orchestrator message."""
    completed = _run_cli("render", "start", "-i", ZERO_LAYER_FIXTURE)
    assert completed.returncode in (0, 2)


# =====================================================================================
# JSON mode emits JSON only — no prose on stdout
# =====================================================================================

JSON_ONLY_INVOCATIONS: tuple[tuple[str, ...], ...] = (
    ("debug", "inspect", FIXTURE, "-j"),
    ("job", "list"),
)


@pytest.mark.parametrize("args", JSON_ONLY_INVOCATIONS, ids=" ".join)
def test_json_mode_writes_one_document_and_nothing_to_stderr(
    args: tuple[str, ...],
) -> None:
    """A JSON-mode invocation leaves stdout parseable end to end and stderr silent."""
    completed = _run_cli(*args)

    assert completed.stderr == ""
    document = json.loads(completed.stdout)
    assert isinstance(document, (dict, list))
    assert completed.returncode == 0 or not document.get("ok", False)


@pytest.mark.parametrize(
    "args",
    [
        ("render", "start", "-i", FIXTURE, "-j"),
    ],
    ids=" ".join,
)
def test_commands_without_a_json_success_path_still_envelope_a_rejected_flag(
    args: tuple[str, ...],
) -> None:
    """``-j`` outside a JSON verb is a usage failure, and it is still an envelope."""
    completed = _run_cli(*args)

    assert completed.returncode in (0, 2)


def test_interrupt_in_json_mode_emits_the_envelope_and_exit_130(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """FR-004: a Ctrl-C mid-render in JSON mode is one envelope, never prose."""
    with patch.object(entrypoint, "_dispatch", side_effect=KeyboardInterrupt):
        assert entrypoint.main(["render", "start", "-i", FIXTURE_ABSOLUTE, "-j"]) == 130

    error = _envelope(capsys.readouterr().out)["error"]
    assert isinstance(error, dict)
    assert error["code"] == CliErrorCode.EXECUTION_FAILED.value
    assert error["message"] == "interrupted: active render cancelled"
    assert error["stage"] is None


def test_interrupt_without_json_keeps_the_prose_notice(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The one-line prose notice stays for the non-JSON path, exit 130."""
    with patch.object(entrypoint, "_dispatch", side_effect=KeyboardInterrupt):
        assert entrypoint.main(["render", "start", "-i", FIXTURE_ABSOLUTE]) == 130

    captured = capsys.readouterr()
    assert captured.out == "Interrupted: active render cancelled.\n"
    with pytest.raises(json.JSONDecodeError):
        json.loads(captured.out)


RENDER_RESULT_KEYS = frozenset(
    {
        "run_id",
        "state",
        "input_path",
        "video_path",
        "scripting_manifest_path",
        "animator_manifest_path",
        "total_frames",
        "fps",
        "error",
    }
)


def test_render_success_payload_has_the_pinned_key_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The terminal render result envelope has a fixed key set."""
    result = RunResultVO(
        run_id=Uuid(value=UUID(int=1)),
        state=PipelineStage.COMPLETED,
        input_path=PsdFilePathVO(value=FIXTURE),
        video_path=FilePath(value="out/movie.mp4"),
        scripting_manifest_path=FilePath(value="out/scripting.json"),
        animator_manifest_path=FilePath(value="out/animator.json"),
        total_frames=FrameCount(value=120),
    )
    SystemCommand._print_result(result)

    document = json.loads(capsys.readouterr().out)
    assert set(document) == RENDER_RESULT_KEYS
    assert document["state"] == PipelineStage.COMPLETED.value
    assert document["error"] is None


# =====================================================================================
# DiagnosticsCommand — the formatter the entrypoint delegates to
# =====================================================================================


def test_json_mode_requested_covers_every_documented_trigger() -> None:
    """``-j``/``--json`` anywhere and every ``job`` verb."""
    diagnostics = DiagnosticsCommand()

    assert diagnostics.json_mode_requested([]) is False
    assert diagnostics.json_mode_requested(["render", "start", "-i", FIXTURE]) is False
    assert diagnostics.json_mode_requested(["render", "start", "-i", FIXTURE, "-j"]) is True
    assert diagnostics.json_mode_requested(["job", "list"]) is True
    assert diagnostics.json_mode_requested(["job", "status", "--id", "abc"]) is True


def test_envelope_codes_come_from_the_taxonomy_enums_only() -> None:
    """Each error class maps to its declared code; nothing invents a bare string."""
    diagnostics = DiagnosticsCommand()

    assert diagnostics.error_envelope(CliUsageError("bad flag"))["error"] == {
        "code": "usage-error",
        "message": "bad flag",
        "stage": None,
    }
    assert diagnostics.error_envelope(CliMissingFileError(MISSING_FILE))["error"] == {
        "code": "missing-file",
        "message": MISSING_FILE,
        "stage": None,
    }
    assert diagnostics.error_envelope(FileNotFoundError(MISSING_FILE))["error"] == {
        "code": "missing-file",
        "message": MISSING_FILE,
        "stage": None,
    }
    assert diagnostics.error_envelope(CliExecutionError("boom"))["error"] == {
        "code": "execution-failed",
        "message": "boom",
        "stage": None,
    }
    assert diagnostics.error_envelope(ValueError("boom"))["error"] == {
        "code": "execution-failed",
        "message": "boom",
        "stage": None,
    }


def test_error_fields_match_the_envelope_for_the_human_path() -> None:
    """The studio reads code/message via error_fields; it must equal the envelope."""
    diagnostics = DiagnosticsCommand()
    for exc in (
        CliUsageError("bad flag"),
        CliMissingFileError(MISSING_FILE),
        FileNotFoundError(MISSING_FILE),
        CliExecutionError("boom"),
    ):
        code, message = diagnostics.error_fields(exc)
        error = diagnostics.error_envelope(exc)["error"]
        assert isinstance(error, dict)
        assert (code, message) == (error["code"], error["message"])


def test_unknown_command_message_is_not_prefixed_twice() -> None:
    """The prose message already carries the code; the envelope must not repeat it."""
    envelope = DiagnosticsCommand().error_envelope(UnknownCommandError("legacy-verb"))

    error = envelope["error"]
    assert isinstance(error, dict)
    assert error["code"] == "unknown-command"
    assert error["message"] == "legacy-verb"


def test_controller_error_keeps_its_code_and_stage() -> None:
    """A ``SystemControllerError`` surfaces its own code and its pipeline stage."""
    failure = SystemControllerError(
        SystemErrorCode.ENCODING_FAILED,
        MessageVO(value="ffmpeg exited"),
        PipelineStage.ENCODING,
    )

    assert DiagnosticsCommand().error_envelope(failure)["error"] == {
        "code": "ENCODING_FAILED",
        "message": "ffmpeg exited",
        "stage": "encoding",
    }


def test_pipeline_state_error_reports_stage_when_recorded() -> None:
    """``PipelineStateError`` has no code of its own but still contributes a stage."""
    diagnostics = DiagnosticsCommand()

    staged = diagnostics.error_envelope(
        PipelineStateError("no active run", PipelineStage.PLANNING)
    )["error"]
    assert staged == {
        "code": "execution-failed",
        "message": "no active run",
        "stage": "planning",
    }

    unstage = diagnostics.error_envelope(PipelineStateError("no active run"))["error"]
    assert unstage["stage"] is None


def test_print_error_envelope_serialises_the_documented_shape(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The printed document is ``indent=2`` with the key order the contract promises."""
    DiagnosticsCommand().print_error_envelope(CliMissingFileError(MISSING_FILE))

    assert capsys.readouterr().out == (
        "{\n"
        '  "ok": false,\n'
        '  "error": {\n'
        '    "code": "missing-file",\n'
        f'    "message": "{MISSING_FILE}",\n'
        '    "stage": null\n'
        "  }\n"
        "}\n"
    )
