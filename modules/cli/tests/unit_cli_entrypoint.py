"""Acceptance and E2E coverage for the local CLI entrypoint."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import modules.root_cli_main_entry as entrypoint
from modules.shared.src.common.taxonomy_common_vo import FilePath


def test_help_returns_zero_and_contains_actual_commands(capsys) -> None:
    """--help exits 0 and lists available commands."""
    assert entrypoint.main(["--help"]) == 0
    output = capsys.readouterr().out
    assert "render <file.psd>" in output
    assert "inspect <file.psd>" in output
    assert "manifest <file.psd>" in output
    assert "debug" in output
    assert "job" in output


def test_no_args_launches_interactive_studio(monkeypatch) -> None:
    """Empty argv invokes run_studio exactly once."""
    called = {"count": 0}

    def fake_studio() -> int:
        called["count"] += 1
        return 0

    monkeypatch.setattr("modules.root_cli_main_entry.run_studio", fake_studio)
    assert entrypoint.main([]) == 0
    assert called["count"] == 1


def test_unknown_command_is_deterministic(capsys) -> None:
    """Unknown commands produce a stable error message."""
    assert entrypoint.main(["legacy-unknown"]) == 2
    output = capsys.readouterr().out
    assert "unknown-command" in output


def test_missing_file_fails_before_dispatch(capsys) -> None:
    """Missing input file reports error before dispatch."""
    assert entrypoint.main(["render", "missing.psd"]) == 2
    output = capsys.readouterr().out
    assert "missing-file" in output


def test_render_dispatch_delegates_to_system_command(monkeypatch) -> None:
    """Render args are forwarded to the command surface."""
    called: list[list[str]] = []

    def fake_render(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_cmd_render", fake_render)
    assert entrypoint.main(["render", "fixture.psd"]) == 0
    assert called == [["fixture.psd"]]


def test_inspect_dispatch_delegates_to_inspect_command(monkeypatch) -> None:
    """Inspect args are forwarded to inspect handler."""
    called: list[list[str]] = []

    def fake_inspect(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_cmd_inspect", fake_inspect)
    assert entrypoint.main(["inspect", "fixture.psd", "-l"]) == 0
    assert called == [["fixture.psd", "-l"]]


def test_job_dispatch_delegates_to_job_command(monkeypatch) -> None:
    """Job args are forwarded to job handler."""
    called: list[list[str]] = []

    def fake_job(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_cmd_job", fake_job)
    assert entrypoint.main(["job", "status"]) == 0
    assert called == [["status"]]


def test_studio_in_action_stop_iteration_exits_cleanly(monkeypatch) -> None:
    """EOF at an in-action prompt ends the loop without a traceback."""

    class _FlakyStudio:
        def render_menu(self) -> str:
            return "4"

        def run_once(self, _choice: str) -> int | None:
            raise StopIteration

    monkeypatch.setattr(
        "modules.root_cli_main_entry.build_studio", lambda: _FlakyStudio()
    )
    buffer_out = io.StringIO()
    with contextlib.redirect_stdout(buffer_out):
        assert entrypoint.run_studio() == 0
    assert "Traceback" not in buffer_out.getvalue()


def test_python_entrypoint_help_is_executable() -> None:
    """Running the entrypoint directly prints usage."""
    repository_root = Path(__file__).resolve().parents[3]
    completed = subprocess.run(  # nosec B603
        [
            sys.executable,
            str(repository_root / "modules/root_cli_main_entry.py"),
            "--help",
        ],
        env={**os.environ, "PYTHONPATH": str(repository_root)},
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
    assert (tmp_path / ".psdtimelapse").is_symlink() or (
        tmp_path / ".psdtimelapse"
    ).is_dir()
    assert (tmp_path / ".gitignore").is_file()
    assert ".psdtimelapse" in (tmp_path / ".gitignore").read_text(encoding="utf-8")


def test_take_config_path_reads_both_flag_forms(tmp_path: Path, monkeypatch) -> None:
    """--config and --config=path both pop themselves out of the argument list."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    config_file = tmp_path / "config.json"
    config_file.write_text("{}", encoding="utf-8")

    spaced = ["fixture.psd", "--config", str(config_file)]
    assert entrypoint._take_config_path(spaced) == FilePath(value=str(config_file))
    assert spaced == ["fixture.psd"]

    equals = [f"--config={config_file}", "status"]
    assert entrypoint._take_config_path(equals) == FilePath(value=str(config_file))
    assert equals == ["status"]


def test_take_config_path_falls_back_to_environment(
    tmp_path: Path, monkeypatch
) -> None:
    """$PSD_TIMELAPSE_CONFIG matches the API entrypoint's contract."""
    config_file = tmp_path / "env-config.json"
    config_file.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("PSD_TIMELAPSE_CONFIG", str(config_file))
    assert entrypoint._take_config_path([]) == FilePath(value=str(config_file))


def test_take_config_path_prefers_flag_over_environment(
    tmp_path: Path, monkeypatch
) -> None:
    """An explicit flag wins over the inherited environment value."""
    env_file = tmp_path / "env-config.json"
    env_file.write_text("{}", encoding="utf-8")
    flag_file = tmp_path / "flag-config.json"
    flag_file.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("PSD_TIMELAPSE_CONFIG", str(env_file))
    assert entrypoint._take_config_path(["--config", str(flag_file)]).value == str(
        flag_file
    )


def test_missing_config_file_reports_missing_file(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """A typo in --config is a missing file, not a silent default run."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    psd = tmp_path / "fixture.psd"
    psd.write_bytes(b"")
    assert (
        entrypoint.main(["render", str(psd), "--config", str(tmp_path / "nope.json")])
        == 2
    )
    assert "missing-file" in capsys.readouterr().out


def test_render_rejects_a_second_positional(tmp_path: Path, capsys) -> None:
    """render a.psd b.psd is a usage error naming the render usage."""
    first = tmp_path / "a.psd"
    first.write_bytes(b"")
    second = tmp_path / "b.psd"
    second.write_bytes(b"")
    assert entrypoint.main(["render", str(first), str(second)]) == 2
    output = capsys.readouterr().out
    assert "Extra positional" in output
    assert str(second) in output
    assert "Usage: render <file.psd>" in output


def test_inspect_rejects_a_second_positional(tmp_path: Path, capsys) -> None:
    """inspect with two files is a usage error naming the inspect usage."""
    first = tmp_path / "a.psd"
    first.write_bytes(b"")
    second = tmp_path / "b.psd"
    second.write_bytes(b"")
    assert entrypoint.main(["inspect", str(first), str(second)]) == 2
    output = capsys.readouterr().out
    assert "Extra positional" in output
    assert "Usage: inspect <file.psd>" in output


def test_manifest_rejects_a_second_positional(tmp_path: Path, capsys) -> None:
    """manifest with two inputs is a usage error naming the manifest usage."""
    first = tmp_path / "a.json"
    first.write_text("{}", encoding="utf-8")
    second = tmp_path / "b.json"
    second.write_text("{}", encoding="utf-8")
    assert entrypoint.main(["manifest", str(first), str(second)]) == 2
    output = capsys.readouterr().out
    assert "Extra positional" in output
    assert "Usage: manifest <file.psd>" in output


def test_debug_ui_rejects_unknown_flags(tmp_path: Path, capsys) -> None:
    """debug ui fixture.psd --bogus is a usage error naming the debug ui usage."""
    fixture = tmp_path / "fixture.psd"
    fixture.write_bytes(b"")
    assert entrypoint.main(["debug", "ui", str(fixture), "--bogus"]) == 2
    output = capsys.readouterr().out
    assert "Unknown argument" in output
    assert "--bogus" in output
    assert "Usage: debug ui <file.psd>" in output


def test_debug_subcommands_reject_unexpected_positionals(
    tmp_path: Path, capsys
) -> None:
    """A stray positional after the flags is a usage error, not a silent skip."""
    fixture = tmp_path / "fixture.psd"
    fixture.write_bytes(b"")
    for subcommand in ("ui", "mockup", "cursor"):
        assert entrypoint.main(["debug", subcommand, str(fixture), "stray"]) == 2
        output = capsys.readouterr().out
        assert "Unknown argument" in output
        assert "stray" in output


def test_scripting_alias_missing_file_is_a_usage_error(capsys) -> None:
    """scripting parse without a file argument is a usage error, not a traceback."""
    assert entrypoint.main(["scripting", "parse"]) == 2
    output = capsys.readouterr().out
    assert (
        "Usage: scripting <parse|classify|validate|run-pipeline> <file.psd>" in output
    )


def test_scripting_alias_missing_file_is_a_usage_error_json(capsys) -> None:
    """scripting parse -j without a file argument still uses the envelope."""
    assert entrypoint.main(["scripting", "parse", "-j"]) == 2
    output = capsys.readouterr().out
    assert "usage-error" in output
    assert "Usage: inspect <file.psd>" in output


def test_animator_alias_missing_file_is_a_usage_error(capsys) -> None:
    """animator without a file argument is a usage error, not a traceback."""
    assert entrypoint.main(["animator"]) == 2
    output = capsys.readouterr().out
    assert "Usage: animator <file.psd>" in output


def test_animator_alias_rejects_extra_positionals(capsys) -> None:
    """animator with two positionals is a usage error, not a silent drop."""
    assert entrypoint.main(["animator", "a.psd", "b.psd"]) == 2
    output = capsys.readouterr().out
    assert "Usage: animator <file.psd>" in output


def test_scripting_alias_missing_file_json_mode(capsys) -> None:
    """scripting parse -j without a file still reaches the envelope."""
    assert entrypoint.main(["scripting", "parse", "-j"]) == 2
    output = capsys.readouterr().out
    document = json.loads(output)
    assert document["error"]["code"] == "usage-error"
    assert "Usage: inspect <file.psd>" in document["error"]["message"]


def test_compositor_alias_rejects_extra_positionals(capsys) -> None:
    """compositor compose with two positionals is a usage error, not a silent drop."""
    assert entrypoint.main(["compositor", "compose", "a.psd", "b.psd"]) == 2
    output = capsys.readouterr().out
    assert "Usage: compositor compose <file.psd>" in output


def test_locked_field_in_config_is_a_usage_error(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """A config that moves the certified output spec stops before rendering."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    psd = tmp_path / "fixture.psd"
    psd.write_bytes(b"")
    config_file = tmp_path / "locked.json"
    config_file.write_text('{"fps": 24}', encoding="utf-8")
    assert entrypoint.main(["render", str(psd), "--config", str(config_file)]) == 2
    output = capsys.readouterr().out
    assert "fps" in output
    assert "certified output spec" in output
    assert "PRD.md" in output


def test_job_config_reports_file_overrides(tmp_path: Path, monkeypatch, capsys) -> None:
    """job config shows preset overrides while locked fields stay certified."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    config_file = tmp_path / "preset.json"
    config_file.write_text(
        f'{{"preset": "slow", "output_dir": "{tmp_path}"}}', encoding="utf-8"
    )
    assert entrypoint.main(["job", "config", "--config", str(config_file)]) == 0
    output = capsys.readouterr().out
    assert '"preset": "slow"' in output
    assert '"width": 1080' in output
    assert '"fps": 30.0' in output
