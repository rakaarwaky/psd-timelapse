"""Unit tests for the interactive terminal studio (English UI)."""

import builtins
import contextlib
import io
import os
import re
from pathlib import Path

import pytest

from modules.cli.src.surface_cli_interactive_command import (
    InteractiveStudio,
    _path_matches,
    _render_banner,
)
from modules.root_cli_main_entry import (
    build_studio,
    run_studio,
)
from modules.root_cli_main_entry import (
    main as classic_main,
)
from modules.root_cli_main_entry import (
    main as interactive_main,
)


def _strip_ansi(text: str) -> str:
    """Remove ANSI escape codes so assertions match the plain message."""
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


from modules.cli.src.taxonomy_cli_error import CliExecutionError
from modules.scripting.src.taxonomy_scripting_error import PsdValidationError
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO


def _studio() -> InteractiveStudio:
    return build_studio()


FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-front-shirt.psd"


def _feed(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    answers_iter = iter(answers)
    monkeypatch.setattr(builtins, "input", lambda *a: next(answers_iter))


def test_unknown_option_prints_error_then_exit(monkeypatch) -> None:
    _feed(monkeypatch, ["9", "0"])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert run_studio() == 0
    assert "Unknown option: 9" in _strip_ansi(buffer.getvalue())
    assert "Goodbye!" in _strip_ansi(buffer.getvalue())


def test_help_option_lists_cli_equivalents(monkeypatch) -> None:
    _feed(monkeypatch, ["6", "0"])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert run_studio() == 0
    out = buffer.getvalue()
    assert "psd render -i" in out
    assert "scripting" not in out
    assert "animator" not in out


def test_menu_only_exposes_non_interactive_commands() -> None:
    studio = _studio()
    labels = [desc.split(":")[0].strip() for _num, _letter, desc, _fn in studio._menu_rows()]
    assert labels == ["render", "job", "debug", "account", "init", "help"]


def test_scripting_manifest_flow_writes_file(monkeypatch, tmp_path: Path) -> None:
    studio = _studio()
    studio._session.current_psd = PsdFilePathVO(value=str(FIXTURE))
    target = tmp_path / "manifest.json"
    _feed(
        monkeypatch,
        [
            "",  # reuse current PSD
            str(target),  # explicit manifest output
        ],
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = studio.action_scripting_manifest()
    assert code == 0
    assert target.is_file()


def test_missing_and_wrong_extension_reprompt(monkeypatch, tmp_path: Path) -> None:
    studio = _studio()
    (tmp_path / "artwork.psb").write_bytes(b"fake")
    _feed(
        monkeypatch,
        [
            "/does/not/exist.psd",  # not found
            str(tmp_path / "artwork.psb"),  # wrong extension
            "q",  # cancel
        ],
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio._ensure_psd() is None
    out = buffer.getvalue()
    assert "File not found" in out
    assert "only .psd is accepted" in out


def test_classic_no_args_launches_interactive(monkeypatch) -> None:
    called = {"count": 0}

    def _fake_run_studio() -> int:
        called["count"] += 1
        return 0

    monkeypatch.setattr(
        "modules.root_cli_main_entry.run_studio",
        _fake_run_studio,
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert interactive_main([]) == 0
    assert called["count"] == 1


def test_classic_with_args_stays_non_interactive(monkeypatch) -> None:
    monkeypatch.setattr(
        builtins,
        "input",
        lambda *a: (_ for _ in ()).throw(AssertionError("input called")),
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert classic_main(["--help"]) == 0
    assert "Usage:" in buffer.getvalue()


def test_psd_console_script_registered() -> None:
    from pathlib import Path as P

    pyproject = P(__file__).resolve().parents[3] / "pyproject.toml"
    content = pyproject.read_text(encoding="utf-8")
    assert 'psd = "modules.root_cli_main_entry:main"' in content


# ── WP-06 studio presentation ──────────────────────────────
def test_banner_collapses_when_narrow_and_boxes_when_wide() -> None:
    narrow = _render_banner(24)
    assert "\n" not in narrow.strip()
    assert "PSD Timelapse Interactive" in narrow

    wide = _render_banner(80)
    lines = wide.splitlines()
    assert len(lines) == 3
    assert lines[0] == lines[2]
    assert len(lines[0]) <= 60  # capped, never overflows the rule


def test_path_completion_prefers_psd_and_directories(tmp_path: Path) -> None:
    (tmp_path / "art.psd").write_bytes(b"")
    (tmp_path / "notes.txt").write_bytes(b"")
    (tmp_path / "sub").mkdir()
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        bare = _path_matches("")
        assert any(name.endswith("art.psd") for name in bare)
        assert not any(name.endswith("notes.txt") for name in bare)
        assert any(name.rstrip(os.sep).endswith("sub") for name in bare)
        explicit = _path_matches("no")
        assert any(name.endswith("notes.txt") for name in explicit)
    finally:
        os.chdir(cwd)


def test_letter_mnemonic_and_number_reach_the_same_action(monkeypatch) -> None:
    studio = build_studio()
    _feed(monkeypatch, [])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("h") == studio.run_once("6") == 0
    out = buffer.getvalue()
    assert out.count("psd render -i") == 2


def test_unknown_option_via_letter_still_reports(monkeypatch) -> None:
    studio = build_studio()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("z") == 1
    assert "Unknown option: z" in _strip_ansi(buffer.getvalue())


def test_failed_action_prints_taxonomy_code_not_bare_message(monkeypatch) -> None:
    studio = build_studio()

    def _boom() -> int:
        raise FileNotFoundError("/nope/missing.psd")

    monkeypatch.setattr(studio, "action_debug", _boom)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("3") == 1
    out = buffer.getvalue()
    assert "missing-file" in out
    assert "! Error:" not in out  # the discarded-taxonomy format is gone


def test_taxonomy_error_is_reported_and_loop_survives(monkeypatch) -> None:
    studio = build_studio()

    def _boom() -> int:
        raise PsdValidationError("no layers found")

    monkeypatch.setattr(studio, "action_debug", _boom)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("3") == 1
    out = buffer.getvalue()
    assert "validation-failed" in out
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("z") == 1
    assert "Unknown option: z" in _strip_ansi(buffer.getvalue())


def test_cli_domain_error_is_caught_like_a_builtin(monkeypatch) -> None:
    studio = build_studio()

    def _boom() -> int:
        raise CliExecutionError("pipeline wedged")

    monkeypatch.setattr(studio, "action_debug", _boom)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("3") == 1
    assert "execution-failed" in buffer.getvalue()


def test_explicit_output_path_is_echoed_resolved(monkeypatch, tmp_path: Path) -> None:
    from rich.console import Console

    from modules.cli.src.surface_cli_interactive_command import _ask_optional_output

    target = tmp_path / "movie.mp4"
    _feed(monkeypatch, [str(target)])
    # width=300 leaves room for pytest's long tmp_path so the echoed path is
    # not soft-wrapped, keeping the single-line assertion stable across CIs.
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _ask_optional_output(
            Console(width=300, file=buffer), "MP4 output path"
        )
    assert result is not None and result.value == str(target.resolve())
    assert str(target.resolve()) in buffer.getvalue()


def test_directory_output_is_rejected_and_reprompted(
    monkeypatch, tmp_path: Path
) -> None:
    from rich.console import Console

    from modules.cli.src.surface_cli_interactive_command import _ask_optional_output

    _feed(monkeypatch, [str(tmp_path), str(tmp_path / "manifest.json")])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _ask_optional_output(
            Console(width=300, file=buffer), "Manifest output path"
        )
    assert result is not None
    assert result.value == str((tmp_path / "manifest.json").resolve())
    out = buffer.getvalue()
    assert "is a directory" in out


def test_render_flag_picker_forwards_selected_flags(
    monkeypatch, tmp_path: Path
) -> None:
    studio = build_studio()
    studio._session.current_psd = PsdFilePathVO(value=str(FIXTURE))
    captured: dict[str, object] = {}

    def _fake_run_start(
        input_path: str,
        output_path: str | None = None,
        *,
        wait: bool = False,
        raster_backend: str | None = None,
        progress_callback=None,
        png_sequence: bool = False,
        background: str | None = None,
    ) -> int:
        captured.update(
            {
                "input_path": input_path,
                "output_path": output_path,
                "wait": wait,
                "raster_backend": raster_backend,
                "png_sequence": png_sequence,
                "background": background,
            }
        )
        return 0

    monkeypatch.setattr(studio._system_command, "run_start", _fake_run_start)
    out_file = tmp_path / "out.mp4"
    _feed(
        monkeypatch,
        [
            "",  # reuse current PSD
            str(out_file),  # -o
            "2",  # --cpu
            "2",  # --white
            "2",  # --png
            "2",  # async (wait=False)
            "",  # --config (auto)
            "y",  # confirm
        ],
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("r") == 0
    assert captured == {
        "input_path": str(FIXTURE),
        "output_path": str(out_file.resolve()),
        "wait": False,
        "raster_backend": "cpu",
        "png_sequence": True,
        "background": "white",
    }
    assert "--cpu --white --png" in " ".join(_strip_ansi(buffer.getvalue()).split())


def test_job_menu_dispatches_list_status_and_cancel(monkeypatch) -> None:
    studio = build_studio()
    calls: list[tuple[str, str | None]] = []
    monkeypatch.setattr(
        studio._system_command,
        "run_job_list",
        lambda: calls.append(("list", None)) or 0,
    )
    monkeypatch.setattr(
        studio._system_command,
        "run_status",
        lambda run_id=None: calls.append(("status", run_id)) or 0,
    )
    monkeypatch.setattr(
        studio._system_command,
        "run_cancel",
        lambda run_id=None: calls.append(("cancel", run_id)) or 0,
    )
    _feed(monkeypatch, ["list", "status", "run-123", "cancel", "run-456"])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("j") == 0
        assert studio.run_once("2") == 0
        assert studio.run_once("j") == 0
    assert calls == [
        ("list", None),
        ("status", "run-123"),
        ("cancel", "run-456"),
    ]


def test_debug_menu_dispatches_inspect_and_mockup(monkeypatch, tmp_path: Path) -> None:
    studio = build_studio()
    studio._session.current_psd = PsdFilePathVO(value=str(FIXTURE))
    calls: list[tuple[str, object]] = []
    assert studio._debug_command is not None
    monkeypatch.setattr(
        studio._debug_command,
        "run_inspect",
        lambda psd, as_json=False: calls.append(("inspect", as_json)) or 0,
    )
    monkeypatch.setattr(
        studio._debug_command,
        "run_mockup",
        lambda psd, frame_index=None, output_dir=None, contact_sheet=False: (
            calls.append(("mockup", (frame_index, output_dir, contact_sheet))) or 0
        ),
    )
    _feed(
        monkeypatch,
        [
            "inspect",
            "",  # reuse current PSD
            "--json",
            "mockup",
            "",  # reuse current PSD
            "12",  # -f 12
            str(tmp_path),  # -o tmp_path
            "--contact-sheet",
        ],
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("d") == 0
        assert studio.run_once("3") == 0
    assert calls == [
        ("inspect", True),
        ("mockup", (12, tmp_path.resolve(), True)),
    ]


def test_init_and_account_list_menu_dispatch(monkeypatch, tmp_path: Path) -> None:
    studio = build_studio()
    _feed(monkeypatch, [str(tmp_path), "list"])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert studio.run_once("5") == 0
        assert studio.run_once("4") == 0
    assert (tmp_path / ".psdtimelapse").exists()
