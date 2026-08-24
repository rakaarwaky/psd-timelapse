"""Acceptance and E2E coverage for the local CLI entrypoint."""

from __future__ import annotations

import subprocess  # nosec B404
import sys
from pathlib import Path

import modules.root_cli_main_entry as entrypoint


def test_help_returns_zero_and_contains_actual_commands(capsys) -> None:
    """--help exits 0 and lists available commands."""
    assert entrypoint.main(["--help"]) == 0
    output = capsys.readouterr().out
    assert "scripting parse" in output
    assert "animator" in output
    assert "system run" in output


def test_no_args_launches_interactive_studio(monkeypatch) -> None:
    """Empty argv invokes run_studio exactly once."""
    called = {"count": 0}

    def fake_studio() -> int:
        called["count"] += 1
        return 0

    monkeypatch.setattr(
        "modules.root_cli_main_entry.run_studio", fake_studio
    )
    assert entrypoint.main([]) == 0
    assert called["count"] == 1


def test_unknown_command_is_deterministic(capsys) -> None:
    """Unknown commands produce a stable error message."""
    assert entrypoint.main(["legacy-compose"]) == 2
    output = capsys.readouterr().out
    assert "unknown-command" in output


def test_removed_compositor_commands_are_rejected(capsys) -> None:
    """Removed compositor commands return usage hint."""
    assert entrypoint.main(["compositor", "load", "fixture.psd"]) == 2
    output = capsys.readouterr().out
    assert "Usage: compositor compose" in output


def test_missing_file_fails_before_dispatch(capsys) -> None:
    """Missing input file reports error before dispatch."""
    assert entrypoint.main(["scripting", "parse", "missing.psd"]) == 2
    output = capsys.readouterr().out
    assert "missing-file" in output


def test_scripting_dispatch_delegates_to_command_surface(monkeypatch) -> None:
    """Scripting args are forwarded to the command surface."""
    called: list[list[str]] = []

    def fake_scripting(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_cmd_scripting", fake_scripting)
    assert entrypoint.main(["scripting", "parse", "fixture.psd"]) == 0
    assert called == [["parse", "fixture.psd"]]


def test_system_dispatch_delegates_to_command_surface(monkeypatch) -> None:
    """System args are forwarded to the command surface."""
    called: list[list[str]] = []

    def fake_system(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_cmd_system", fake_system)
    assert entrypoint.main(["system", "status"]) == 0
    assert called == [["status"]]


def test_python_entrypoint_help_is_executable() -> None:
    """Running the entrypoint directly prints usage."""
    repository_root = Path(__file__).resolve().parents[3]
    completed = subprocess.run(  # nosec B603
        [
            sys.executable,
            str(repository_root / "modules/root_cli_main_entry.py"),
            "--help",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0
    assert "Usage: psd-timelapse" in completed.stdout


def test_root_pyproject_declares_installed_entrypoint() -> None:
    """pyproject.toml declares the console script entrypoint."""
    repository_root = Path(__file__).resolve().parents[3]
    pyproject = (repository_root / "pyproject.toml").read_text(encoding="utf-8")
    assert 'psd-timelapse = "modules.root_cli_main_entry:main"' in pyproject


def test_init_dispatch_creates_workspace_and_symlinks(tmp_path: Path, capsys) -> None:
    """init command creates workspace structure and gitignore."""
    assert entrypoint.main(["init", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert ".psdtimelapse" in output
    assert (tmp_path / ".psdtimelapse").is_symlink() or (tmp_path / ".psdtimelapse").is_dir()
    assert (tmp_path / ".gitignore").is_file()
    assert ".psdtimelapse" in (tmp_path / ".gitignore").read_text(encoding="utf-8")
