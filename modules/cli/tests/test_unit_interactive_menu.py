"""Unit tests for the interactive terminal studio (English UI)."""

import builtins
import contextlib
import io
from pathlib import Path

import pytest

from modules.cli.src.surface_cli_interactive_menu import InteractiveStudio
from modules.root_cli_main_entry import main as classic_main
from modules.root_interactive_main_entry import (
    build_studio,
    run_studio,
)
from modules.root_interactive_main_entry import (
    main as interactive_main,
)
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO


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
    assert "Unknown option: 9" in buffer.getvalue()
    assert "Goodbye!" in buffer.getvalue()


def test_help_option_lists_cli_equivalents(monkeypatch) -> None:
    _feed(monkeypatch, ["6", "0"])
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert run_studio() == 0
    assert "psd-timelapse system run" in buffer.getvalue()


def test_scripting_manifest_flow_writes_file(monkeypatch, tmp_path: Path) -> None:
    studio = _studio()
    studio._current_psd = PsdFilePathVO(value=str(FIXTURE))
    target = tmp_path / "manifest.json"
    _feed(
        monkeypatch,
        [
            "",                      # reuse current PSD
            str(target),             # explicit manifest output
        ],
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = studio.run_once("2")
    assert code == 0
    assert target.is_file()


def test_missing_and_wrong_extension_reprompt(monkeypatch, tmp_path: Path) -> None:
    studio = _studio()
    (tmp_path / "artwork.psb").write_bytes(b"fake")
    _feed(
        monkeypatch,
        [
            "/does/not/exist.psd",          # not found
            str(tmp_path / "artwork.psb"),  # wrong extension
            "q",                            # cancel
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
        "modules.root_interactive_main_entry.run_studio",
        _fake_run_studio,
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert interactive_main([]) == 0
    assert called["count"] == 1


def test_classic_with_args_stays_non_interactive(monkeypatch) -> None:
    monkeypatch.setattr(
        builtins, "input", lambda *a: (_ for _ in ()).throw(AssertionError("input called"))
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        assert classic_main(["--help"]) == 0
    assert "Usage:" in buffer.getvalue()


def test_psd_console_script_registered() -> None:
    from pathlib import Path as P

    pyproject = P(__file__).resolve().parents[3] / "pyproject.toml"
    content = pyproject.read_text(encoding="utf-8")
    assert 'psd = "modules.root_interactive_main_entry:main"' in content
