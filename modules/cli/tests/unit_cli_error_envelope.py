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
from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameCount, Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_error import PipelineStateError
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.taxonomy_cli_error import (
    CliExecutionError,
    CliMissingFileError,
    CliUsageError,
    UnknownCommandError,
)
from modules.shared.src.taxonomy_cli_vo import CliErrorCode
from modules.shared.src.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.shared.src.taxonomy_system_vo import (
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
# In-process cases resolve against the caller's cwd, so they need an absolute path.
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


def test_inspect_json_is_byte_identical_across_runs() -> None:
    """Two ``inspect -j`` runs on one fixture produce identical bytes."""
    first = _run_cli("inspect", FIXTURE, "-j")
    second = _run_cli("inspect", FIXTURE, "-j")

    assert first.returncode == second.returncode == 0
    assert first.stderr == second.stderr == ""
    assert first.stdout == second.stdout
    assert json.loads(first.stdout) == json.loads(second.stdout)


def test_debug_inspect_json_is_byte_identical_across_runs() -> None:
    """Two ``debug inspect -j`` runs on one fixture produce identical bytes."""
    first = _run_cli("debug", "inspect", FIXTURE, "-j")
    second = _run_cli("debug", "inspect", FIXTURE, "-j")

    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout
    assert json.loads(first.stdout)


def test_error_envelope_is_byte_identical_across_runs() -> None:
    """A repeated failure reproduces the same envelope bytes, not a drifting message."""
    first = _run_cli("inspect", MISSING_FILE, "-j")
    second = _run_cli("inspect", MISSING_FILE, "-j")

    assert first.returncode == second.returncode
    assert first.stdout == second.stdout
    _envelope(first.stdout)


def test_manifest_is_deterministic_for_a_fixed_destination(
    tmp_path: Path,
) -> None:
    """Manifest stdout and both written manifests depend only on the input, not the run."""
    first_dir = tmp_path / "first"
    second_dir = tmp_path / "second"
    first_dir.mkdir()
    second_dir.mkdir()

    first = _run_cli("manifest", FIXTURE, "-o", str(first_dir / "m.json"))
    second = _run_cli("manifest", FIXTURE, "-o", str(second_dir / "m.json"))

    assert first.returncode == second.returncode == 0
    # ``-o`` supplies only the destination directory; the file names are derived from
    # the input stem, so the two prose lines differ by nothing but that directory.
    assert first.stdout.replace(str(first_dir), "<dir>") == second.stdout.replace(
        str(second_dir), "<dir>"
    )
    assert "<dir>/scripting-sycan-pants.json" in first.stdout.replace(
        str(first_dir), "<dir>"
    )
    assert "<dir>/animator-sycan-pants.json" in first.stdout.replace(
        str(first_dir), "<dir>"
    )

    for name in ("scripting-sycan-pants.json", "animator-sycan-pants.json"):
        left = (first_dir / name).read_bytes()
        right = (second_dir / name).read_bytes()
        assert left == right, f"{name} is not byte-stable"
        document = json.loads(left)
        assert {"total_frames", "fps", "duration_seconds", "layers"} <= set(document)


# =====================================================================================
# AC-2 / AC-3 — one shared envelope on failure, non-zero exit; exit 0 on success
# =====================================================================================


@pytest.mark.parametrize(
    ("args", "expected_code", "expected_exit"),
    [
        (["inspect", MISSING_FILE, "-j"], CliErrorCode.MISSING_FILE, 2),
        (["inspect", ZERO_LAYER_FIXTURE, "-j"], CliErrorCode.VALIDATION_FAILED, 2),
        (["render", MISSING_FILE, "-j"], CliErrorCode.MISSING_FILE, 2),
        (["job", "result", "not-a-uuid"], CliErrorCode.EXECUTION_FAILED, 1),
        (["job", "bogus"], CliErrorCode.UNKNOWN_COMMAND, 2),
        (["legacy-unknown-verb", "-j"], CliErrorCode.UNKNOWN_COMMAND, 2),
        (["inspect", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["render", FIXTURE, "extra.psd", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["inspect", FIXTURE, "extra.psd", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["manifest", FIXTURE, "extra.psd", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["debug", "ui", FIXTURE, "--bogus", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["debug", "ui", FIXTURE, "stray", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["init", "one-dir", "two-dir", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["manifest", FIXTURE, "--stage", "bogus", "-j"], CliErrorCode.USAGE_ERROR, 2),
        (["debug", "bogus", FIXTURE, "-j"], CliErrorCode.UNKNOWN_COMMAND, 2),
        (
            ["compositor", "compose", "a.psd", "b.psd", "-j"],
            CliErrorCode.USAGE_ERROR,
            2,
        ),
    ],
)
def test_failures_emit_the_envelope_and_a_non_zero_exit(
    args: list[str], expected_code: CliErrorCode, expected_exit: int
) -> None:
    """Every JSON-mode failure is one parseable envelope, never prose or a traceback."""
    completed = _run_cli(*args)

    assert completed.returncode == expected_exit
    assert completed.returncode != 0
    assert completed.stderr == ""
    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["code"] == expected_code.value
    assert error["stage"] is None


def test_job_cancel_no_active_run_emits_the_envelope() -> None:
    """T10: ``job cancel`` with no active run is ``execution-failed``, exit 1."""
    aggregate = Mock()
    aggregate.execute.return_value = SystemResponseVO(
        operation=SystemOperationVO.CANCEL_RENDER,
        cancelled=False,
    )
    command = SystemCommand(aggregate)
    with pytest.raises(CliExecutionError, match="no active render to cancel"):
        command.run_cancel()


def test_job_result_no_terminal_evidence_emits_the_envelope() -> None:
    """T10: ``job result`` with no terminal run is ``execution-failed``, exit 1."""
    aggregate = Mock()
    aggregate.execute.return_value = SystemResponseVO(
        operation=SystemOperationVO.GET_RUN_RESULT,
        result=None,
    )
    command = SystemCommand(aggregate)
    with pytest.raises(CliExecutionError, match="no terminal run result available"):
        command.run_result()


def test_job_cancel_no_active_run_envelope_shape() -> None:
    """T10: the subprocess contract for a no-op cancel matches the envelope shape."""
    completed = _run_cli("job", "cancel")
    assert completed.returncode == 1
    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["code"] == CliErrorCode.EXECUTION_FAILED.value
    assert "no active render to cancel" in error["message"]


def test_job_result_no_terminal_evidence_envelope_shape() -> None:
    """T10: the subprocess contract for a no-op result matches the envelope shape."""
    completed = _run_cli("job", "result")
    assert completed.returncode == 1
    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["code"] == CliErrorCode.EXECUTION_FAILED.value
    assert "no terminal run result available" in error["message"]


@pytest.mark.parametrize(
    "args",
    [
        ["debug", "ui", FIXTURE, "--frame", "abc", "-j"],
        ["debug", "mockup", FIXTURE, "--frame", "abc", "-j"],
        ["debug", "cursor", FIXTURE, "--frame", "abc", "-j"],
    ],
    ids=" ".join,
)
def test_malformed_frame_value_is_an_execution_failure(
    args: list[str],
) -> None:
    """--frame abc fails int() before any render; the envelope stays one document."""
    completed = _run_cli(*args)

    assert completed.returncode == 1
    assert completed.stderr == ""
    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["code"] == CliErrorCode.EXECUTION_FAILED.value
    assert error["stage"] is None


def test_missing_file_message_echoes_the_argument_verbatim() -> None:
    """The path in ``error.message`` is the supplied path, unmodified by the CLI."""
    completed = _run_cli("inspect", MISSING_FILE, "-j")

    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["message"] == MISSING_FILE


def test_zero_layer_fixture_surfaces_the_validation_code() -> None:
    """A zero-layer PSD reports ``validation-failed`` with the orchestrator message."""
    completed = _run_cli("inspect", ZERO_LAYER_FIXTURE, "-j")
    assert completed.returncode == 2
    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["code"] == CliErrorCode.VALIDATION_FAILED.value
    assert "no usable layers" in error["message"]
    assert error["stage"] is None


def test_success_never_carries_the_envelope_keys_and_exits_zero() -> None:
    """AC-3's converse: a success payload has no ``ok`` key and exits 0."""
    completed = _run_cli("inspect", FIXTURE, "-j")

    assert completed.returncode == 0
    document = json.loads(completed.stdout)
    assert "ok" not in document
    assert "error" not in document


# =====================================================================================
# Frozen success shape — the pre-task payload keys, compared as sets
# =====================================================================================

BASE_INSPECT_KEYS = frozenset({"file", "canvas", "layers_count"})

SUCCESS_SHAPES: dict[tuple[str, ...], frozenset[str]] = {
    ("inspect", FIXTURE, "-j"): BASE_INSPECT_KEYS | {"layers", "classifications"},
    ("inspect", FIXTURE, "-j", "-l"): BASE_INSPECT_KEYS | {"layers"},
    ("inspect", FIXTURE, "-j", "-c"): BASE_INSPECT_KEYS | {"classifications"},
    ("inspect", FIXTURE, "-j", "-g"): BASE_INSPECT_KEYS,
    ("debug", "inspect", FIXTURE, "-j"): frozenset(
        {"file", "scene_size", "scene_origin", "document_rect", "output_size"}
    ),
    ("job", "status"): frozenset({"state", "percent", "stage", "message"}),
    ("job", "config"): frozenset(
        {
            "width",
            "height",
            "fps",
            "codec",
            "crf",
            "preset",
            "pixel_format",
            "output_dir",
            "workspace_dir",
        }
    ),
    ("system", "status"): frozenset({"state", "percent", "stage", "message"}),
}


@pytest.mark.parametrize("args", sorted(SUCCESS_SHAPES, key=" ".join))
def test_success_json_key_sets_are_unchanged(args: tuple[str, ...]) -> None:
    """P1-02 added no key to any success payload; the frozen top-level set still holds."""
    completed = _run_cli(*args)

    assert completed.returncode == 0
    document = json.loads(completed.stdout)
    assert set(document) == SUCCESS_SHAPES[args]


def test_inspect_nested_payload_keys_are_unchanged() -> None:
    """The nested objects a consumer indexes into keep their pre-task key sets."""
    document = json.loads(_run_cli("inspect", FIXTURE, "-j").stdout)

    assert set(document["canvas"]) == {"width", "height"}
    assert set(document["layers_count"]) == {"top_level", "total"}
    layers = document["layers"]
    assert isinstance(layers, list) and layers
    assert set(layers[0]) == {"index", "name"}
    classifications = document["classifications"]
    assert isinstance(classifications, list) and classifications
    assert set(classifications[0]) == {"name", "category", "reveal_style", "reason"}


# =====================================================================================
# JSON mode emits JSON only — no prose on stdout
# =====================================================================================

JSON_ONLY_INVOCATIONS: tuple[tuple[str, ...], ...] = (
    ("inspect", FIXTURE, "-j"),
    ("inspect", FIXTURE, "-j", "-l"),
    ("inspect", FIXTURE, "-j", "-c"),
    ("inspect", FIXTURE, "-j", "-g"),
    ("debug", "inspect", FIXTURE, "-j"),
    ("job", "status"),
    ("job", "config"),
    ("job", "progress", "11111111-1111-1111-1111-111111111111"),
    ("job", "result", "11111111-1111-1111-1111-111111111111"),
    ("job", "cancel", "11111111-1111-1111-1111-111111111111"),
    ("system", "status"),
)


@pytest.mark.parametrize("args", JSON_ONLY_INVOCATIONS, ids=" ".join)
def test_json_mode_writes_one_document_and_nothing_to_stderr(
    args: tuple[str, ...],
) -> None:
    """A JSON-mode invocation leaves stdout parseable end to end and stderr silent."""
    completed = _run_cli(*args)

    assert completed.stderr == ""
    document = json.loads(completed.stdout)
    assert isinstance(document, dict)
    assert completed.returncode == 0 or not document.get("ok", False)


@pytest.mark.parametrize(
    "args",
    [
        ("manifest", FIXTURE, "-j"),
        ("render", FIXTURE, "-j"),
        ("init", FIXTURE, "-j"),
    ],
    ids=" ".join,
)
def test_commands_without_a_json_success_path_still_envelope_a_rejected_flag(
    args: tuple[str, ...],
) -> None:
    """``-j`` outside a JSON verb is a usage failure, and it is still an envelope."""
    completed = _run_cli(*args)

    assert completed.returncode == 2
    error = _envelope(completed.stdout)["error"]
    assert isinstance(error, dict)
    assert error["code"] == CliErrorCode.USAGE_ERROR.value


def test_alias_verbs_do_not_honour_the_json_flag_on_success(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Known deviation: ``scripting``/``animator`` aliases drop ``-j``, so prose.

    FRD FR-003 makes prose the rule for Scripting and Animator diagnostics; CLI-02 in
    ``modules/cli/BACKLOG.md`` tracks the gap that ``-j`` is ignored on their success
    path. Their failure paths do honour JSON mode because the mode is read from the raw
    argv. Fixing the success path is a behaviour change beyond the error-envelope work.
    """
    assert entrypoint.main(["scripting", "parse", FIXTURE_ABSOLUTE, "-j"]) == 0
    assert entrypoint.main(["scripting", "classify", FIXTURE_ABSOLUTE, "-j"]) == 0

    output = capsys.readouterr().out
    assert "Parsed 1 layers from" in output
    assert "Classified 1 layers" in output
    with pytest.raises(json.JSONDecodeError):
        json.loads(output)


def test_alias_verb_failure_still_uses_the_envelope(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The same aliases do reach the envelope, because JSON mode reads raw argv."""
    assert entrypoint.main(["scripting", "parse", MISSING_ABSOLUTE, "-j"]) == 2

    _envelope(capsys.readouterr().out)


def test_alias_verb_warns_on_stderr_when_json_requested(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """CLI-02 (WP-04 4.5): the success-path deviation is now visible on stderr.

    stdout stays prose (the test above pins that); the notice names the alias
    behaviour and points at the JSON-honouring commands.
    """
    assert entrypoint.main(["scripting", "parse", FIXTURE_ABSOLUTE, "-j"]) == 0

    captured = capsys.readouterr()
    assert "legacy alias" in captured.err
    assert "honoured only on failure" in captured.err
    with pytest.raises(json.JSONDecodeError):
        json.loads(captured.out)


def test_alias_verb_without_json_is_silent_on_stderr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """No flag, no notice — the warning is gated on -j/--json only."""
    assert entrypoint.main(["animator", FIXTURE_ABSOLUTE]) == 0

    assert capsys.readouterr().err == ""


def test_interrupt_in_json_mode_emits_the_envelope_and_exit_130(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """FR-004: a Ctrl-C mid-render in JSON mode is one envelope, never prose."""
    with patch.object(entrypoint, "_dispatch", side_effect=KeyboardInterrupt):
        assert entrypoint.main(["render", FIXTURE_ABSOLUTE, "-j"]) == 130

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
        assert entrypoint.main(["render", FIXTURE_ABSOLUTE]) == 130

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
    """WP-04 4.4: the terminal render/job result envelope has a fixed key set.

    A real render is too slow for the subprocess matrix, so the shape is pinned
    here against the same serializer ``render`` and ``job result`` print through.
    """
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
    """``-j``/``--json`` anywhere, every ``job`` verb, and the ``system`` job alias."""
    diagnostics = DiagnosticsCommand()

    assert diagnostics.json_mode_requested([]) is False
    assert diagnostics.json_mode_requested(["inspect", FIXTURE]) is False
    assert diagnostics.json_mode_requested(["inspect", FIXTURE, "-j"]) is True
    assert diagnostics.json_mode_requested(["inspect", "-j", FIXTURE]) is True
    assert diagnostics.json_mode_requested(["inspect", FIXTURE, "--json"]) is True
    assert diagnostics.json_mode_requested(["job", "status"]) is True
    assert diagnostics.json_mode_requested(["system", "status"]) is True
    assert diagnostics.json_mode_requested(["system", "run", FIXTURE]) is False
    assert diagnostics.json_mode_requested(["system", "run", FIXTURE, "-j"]) is True
    assert diagnostics.json_mode_requested(["system"]) is True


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
