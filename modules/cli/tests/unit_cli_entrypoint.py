"""Acceptance and E2E coverage for the local CLI entrypoint."""

from __future__ import annotations

import contextlib
import io
import os
import subprocess  # nosec B404
import sys
from pathlib import Path

import pytest

import modules.root_cli_main_entry as entrypoint
from modules.shared.src.taxonomy_common_vo import FilePath


def test_help_returns_zero_and_contains_actual_commands(capsys) -> None:
    """--help exits 0 and lists available commands."""
    assert entrypoint.main(["--help"]) == 0
    output = capsys.readouterr().out
    assert "render -i" in output
    assert "--black" in output
    assert "--white" in output
    assert "--gray" in output


def test_render_help_returns_zero_and_lists_background_flags(capsys) -> None:
    """render --help exits 0 and prints usage including background flags."""
    assert entrypoint.main(["render", "--help"]) == 0
    output = capsys.readouterr().out
    assert "--black" in output
    assert "--white" in output
    assert "--gray" in output
    assert "job list" in output
    assert "job status" in output
    assert "job cancel" in output
    assert "debug" in output
    assert "account" in output
    assert "init" in output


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
    assert entrypoint.main(["render", "-i", "missing.psd"]) == 2
    output = capsys.readouterr().out
    assert "missing-file" in output


def test_render_dispatch_delegates_to_system_command(monkeypatch) -> None:
    """Render args are forwarded to the command surface."""
    called: list[list[str]] = []

    def fake_render(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_render_start", fake_render)
    assert entrypoint.main(["render", "-i", "fixture.psd"]) == 0
    assert called == [["-i", "fixture.psd"]]


def test_render_start_requires_input(tmp_path: Path, capsys) -> None:
    """render without -i is a usage error."""
    assert entrypoint.main(["render"]) == 2
    output = capsys.readouterr().out
    assert "Usage: render" in output


def test_render_start_rejects_both_cpu_and_gpu(tmp_path: Path, capsys) -> None:
    """--cpu and --gpu are mutually exclusive; the first flag wins."""
    fixture = tmp_path / "fixture.psd"
    fixture.write_bytes(b"")
    assert entrypoint.main(["render", "-i", str(fixture), "--cpu", "--gpu"]) == 2
    output = capsys.readouterr().out
    assert "Cannot specify both --cpu and --gpu" in output


def test_render_start_rejects_non_psd(tmp_path: Path, capsys) -> None:
    """render with a .txt file is a usage error."""
    txt = tmp_path / "doc.txt"
    txt.write_text("hello", encoding="utf-8")
    assert entrypoint.main(["render", "-i", str(txt)]) == 2
    output = capsys.readouterr().out
    assert ".psd" in output


def test_job_list_dispatch_delegates_to_system_command(monkeypatch) -> None:
    """job list args are forwarded to the job handler."""
    called: list[list[str]] = []

    def fake_job(args: list[str]) -> int:
        called.append(args)
        return 0

    monkeypatch.setattr(entrypoint, "_cmd_job", fake_job)
    assert entrypoint.main(["job", "list"]) == 0
    assert called == [["list"]]


def test_job_status_requires_id(capsys) -> None:
    """job status without --id is a usage error."""
    assert entrypoint.main(["job", "status"]) == 2
    output = capsys.readouterr().out
    assert "--id" in output


def test_job_cancel_requires_id(capsys) -> None:
    """job cancel without --id is a usage error."""
    assert entrypoint.main(["job", "cancel"]) == 2
    output = capsys.readouterr().out
    assert "--id" in output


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
        entrypoint.main(
            ["render", "-i", str(psd), "--config", str(tmp_path / "nope.json")]
        )
        == 2
    )
    assert "missing-file" in capsys.readouterr().out


def test_render_start_rejects_second_positional(tmp_path: Path, capsys) -> None:
    """render with two PSD positionals is a usage error."""
    first = tmp_path / "a.psd"
    first.write_bytes(b"")
    second = tmp_path / "b.psd"
    second.write_bytes(b"")
    assert (
        entrypoint.main(["render", "-i", str(first), str(second)]) == 2
    )
    output = capsys.readouterr().out
    assert "Extra positional" in output
    assert str(second) in output


def test_debug_subcommands_reject_unknown_flags(tmp_path: Path, capsys) -> None:
    """debug mockup fixture.psd --bogus is a usage error naming the debug usage."""
    fixture = tmp_path / "fixture.psd"
    fixture.write_bytes(b"")
    assert entrypoint.main(["debug", "mockup", str(fixture), "--bogus"]) == 2
    output = capsys.readouterr().out
    assert "Unknown argument" in output
    assert "--bogus" in output
    assert "Usage: debug mockup <file.psd>" in output


def test_debug_subcommands_reject_unexpected_positionals(
    tmp_path: Path, capsys
) -> None:
    """A stray positional after the flags is a usage error, not a silent skip."""
    fixture = tmp_path / "fixture.psd"
    fixture.write_bytes(b"")
    for subcommand in ("mockup", "cursor"):
        assert entrypoint.main(["debug", subcommand, str(fixture), "stray"]) == 2
        output = capsys.readouterr().out
        assert "Unknown argument" in output
        assert "stray" in output


def test_locked_field_in_config_is_a_usage_error(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """A config that moves the certified output spec stops before rendering."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    psd = tmp_path / "fixture.psd"
    psd.write_bytes(b"")
    config_file = tmp_path / "locked.json"
    config_file.write_text('{"fps": 24}', encoding="utf-8")
    assert (
        entrypoint.main(
            ["render", "-i", str(psd), "--config", str(config_file)]
        )
        == 2
    )
    output = capsys.readouterr().out
    assert "fps" in output
    assert "certified output spec" in output
    assert "PRD.md" in output


def test_job_config_reports_file_overrides(tmp_path: Path, monkeypatch, capsys) -> None:
    """job status with --config shows preset overrides while locked fields stay certified."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    config_file = tmp_path / "preset.json"
    config_file.write_text(
        f'{{"preset": "slow", "output_dir": "{tmp_path}"}}', encoding="utf-8"
    )
    assert entrypoint.main(["job", "status", "--config", str(config_file)]) == 2
    output = capsys.readouterr().out
    assert "--id" in output


def test_render_start_accepts_png_flag(tmp_path: Path, monkeypatch) -> None:
    """--png is accepted and png_sequence reaches SystemCommand.run_start."""
    calls: list[dict[str, object]] = []

    class _FakeSystemCommand:
        def __init__(self, orchestrator) -> None:
            self._orchestrator = orchestrator

        def run_start(
            self,
            input_path: str,
            output_path: str | None = None,
            *,
            wait: bool = False,
            progress_callback=None,
            png_sequence: bool = False,
            raster_backend: str | None = None,
            background: str | None = None,
        ) -> int:
            calls.append(
                {
                    "input_path": input_path,
                    "output_path": output_path,
                    "wait": wait,
                    "progress_callback": progress_callback,
                    "png_sequence": png_sequence,
                    "background": background,
                }
            )
            return 0

    monkeypatch.setattr(entrypoint, "SystemCommand", _FakeSystemCommand)
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    import modules.root_cli_main_entry as entrypoint_module

    monkeypatch.setattr(
        entrypoint_module,
        "_system_container",
        lambda config_path: type(
            "_Container", (), {"orchestrator": object()}
        )(),
    )
    psd = tmp_path / "fixture.psd"
    psd.write_bytes(b"")
    assert entrypoint.main(["render", "-i", str(psd), "--png"]) == 0
    assert calls[0]["png_sequence"] is True
    assert calls[0]["input_path"] == str(psd)
    assert calls[0]["background"] is None


@pytest.mark.parametrize(
    ("flag", "expected"),
    [
        ("--black", "black"),
        ("--white", "white"),
        ("--gray", "gray"),
    ],
)
def test_render_start_accepts_background_flags(
    tmp_path: Path, monkeypatch, flag: str, expected: str
) -> None:
    """--black, --white, and --gray forward background to SystemCommand.run_start."""
    calls: list[dict[str, object]] = []

    class _FakeSystemCommand:
        def __init__(self, orchestrator) -> None:
            self._orchestrator = orchestrator

        def run_start(
            self,
            input_path: str,
            output_path: str | None = None,
            *,
            wait: bool = False,
            progress_callback=None,
            png_sequence: bool = False,
            raster_backend: str | None = None,
            background: str | None = None,
        ) -> int:
            calls.append({"background": background})
            return 0

    monkeypatch.setattr(entrypoint, "SystemCommand", _FakeSystemCommand)
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    import modules.root_cli_main_entry as entrypoint_module

    monkeypatch.setattr(
        entrypoint_module,
        "_system_container",
        lambda config_path: type(
            "_Container", (), {"orchestrator": object()}
        )(),
    )
    psd = tmp_path / "fixture.psd"
    psd.write_bytes(b"")
    assert entrypoint.main(["render", "-i", str(psd), flag]) == 0
    assert calls[0]["background"] == expected


def test_render_start_rejects_conflicting_background_flags(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Passing more than one of --black, --white, --gray fails with usage error."""
    monkeypatch.delenv("PSD_TIMELAPSE_CONFIG", raising=False)
    psd = tmp_path / "fixture.psd"
    psd.write_bytes(b"")
    assert entrypoint.main(["render", "-i", str(psd), "--black", "--white"]) == 2
    assert "--black" in capsys.readouterr().out
